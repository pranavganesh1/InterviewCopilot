from collections import Counter
from typing import Literal, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field, StrictInt

from app.agents.user_identity import coerce_user_id
from app.gateway.structured import structured_completion
from app.llm.prompts import section_text
from app.llm.safety import wrap_untrusted

EVIDENCE_PROMPT = section_text("feedback", "default")
ASSESS_PROMPT = section_text("feedback", "assess")


class QuestionEvidence(BaseModel):
    turn_index: int
    coverage: Literal["none", "partial", "good", "excellent"]
    observation: str
    evidence_excerpt: str = ""
    turn_id: str | None = None
    excerpt_start: int | None = None
    excerpt_end: int | None = None
    assessed: bool = True
    assisted: bool = False
    assistance_level: int = 0
    # Optional enrichment from persisted turns (filled by report builder / service).
    question: str = ""
    answer: str = ""
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    expected_answer_explanation: str = ""
    corrected_code: str = ""
    time_complexity: str = ""
    space_complexity: str = ""
    score: int | None = None


class AssessedCompetency(BaseModel):
    competency_name: str
    assessment_status: Literal[
        "ASSESSED", "PARTIALLY_ASSESSED", "NOT_ASSESSED", "INSUFFICIENT_EVIDENCE"
    ]
    level: Literal["weak", "developing", "solid", "strong"] | None = None
    observation: str = ""
    confidence: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"


class FeedbackReportContent(BaseModel):
    report_version: int = 1
    session_mode: Literal["strict", "guided"]
    summary_overview: str
    coverage_status: Literal["COMPLETE", "PARTIAL", "MINIMAL"]
    question_assessments: list[QuestionEvidence] = Field(default_factory=list)
    competency_assessments: list[AssessedCompetency] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvement_areas: list[str] = Field(default_factory=list)
    unassessed_topics: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)


class EvidenceState(TypedDict, total=False):
    payload: dict
    meta: dict
    user_id: UUID | None
    evidence: dict
    report: dict


class _EvidenceItem(BaseModel):
    turn_index: StrictInt
    evidence_excerpt: str


class _EvidenceList(BaseModel):
    items: list[_EvidenceItem] = Field(default_factory=list)


class _PracticeAction(BaseModel):
    turn_index: StrictInt
    strategy: Literal["example", "tradeoff", "edge_case", "explain", "independent"]


class _PracticePlan(BaseModel):
    actions: list[_PracticeAction] = Field(default_factory=list)


_STRATEGIES = {
    "example": "Work through a concrete example and explain each step.",
    "tradeoff": "Compare your approach with an alternative and state the tradeoff.",
    "edge_case": "Identify a boundary case and explain how your approach handles it.",
    "explain": "Give your conclusion first, then justify it with one specific detail.",
    "independent": "Try a similar question without hints and explain your reasoning.",
}


async def run_feedback_agent(
    *, payload: dict, meta: dict | None = None, user_id: UUID | None = None
) -> FeedbackReportContent:
    """Select citations and practice exercises. Only saved evaluations can grade answers."""
    report = FeedbackReportContent.model_validate(payload["saved_report"])
    if not report.question_assessments:
        return report

    meta = {**(meta or {}), "agent": "feedback"}
    caller_user_id = user_id or coerce_user_id(meta.get("user_id"))
    # Only pass the fields needed for citation selection. Avoid sending the entire
    # brief, provider metadata, reference notes or candidate history to either call.
    # A legacy turn can have an answer but no saved grade. It can still inform
    # a practice exercise. Its coverage is unknown, never a failing grade.
    turns = [row for row in report.question_assessments if row.answer.strip()]
    if not turns:
        return report
    transcript = [
        {
            "turn_index": row.turn_index,
            "question": wrap_untrusted("question", row.question),
            "answer": wrap_untrusted("answer", row.answer),
            "assisted": row.assisted,
        }
        for row in turns
    ]
    evidence = await structured_completion(
        system=EVIDENCE_PROMPT,
        user_payload={"transcript": transcript},
        schema=_EvidenceList,
        meta=meta,
        max_tokens=900,
        timeout_s=45.0,
        user_id=caller_user_id,
    )
    counts = Counter(item.turn_index for item in evidence.items)
    source_counts = Counter(row.turn_index for row in turns)
    by_index = {row.turn_index: row for row in turns if source_counts[row.turn_index] == 1}
    accepted = {}
    for item in evidence.items:
        row = by_index.get(item.turn_index)
        quote = item.evidence_excerpt
        if (
            row is None
            or counts[item.turn_index] != 1
            or not quote.strip()
            or len(quote) > 240
            or quote not in row.answer
        ):
            continue
        row.evidence_excerpt = quote
        row.excerpt_start = row.answer.index(quote)
        row.excerpt_end = row.excerpt_start + len(quote)
        accepted[item.turn_index] = row
    if not accepted:
        return report

    # A second call ranks practice options. Free-form model judgments never
    # overwrite the report, even when the model also returns a genuine quote.
    context = [
        {
            "turn_index": row.turn_index,
            "question": wrap_untrusted("question", row.question),
            "evidence_excerpt": wrap_untrusted("answer", row.evidence_excerpt),
            "coverage": row.coverage if row.assessed else None,
            "assisted": row.assisted,
            "gaps": [wrap_untrusted("gap", gap) for gap in row.gaps[:2]],
        }
        for row in accepted.values()
    ]
    plan = await structured_completion(
        system=ASSESS_PROMPT,
        user_payload={"extracted_evidence": context},
        schema=_PracticePlan,
        meta=meta,
        max_tokens=300,
        timeout_s=45.0,
        user_id=caller_user_id,
    )
    recommendations = []
    for action in plan.actions:
        row = accepted.pop(action.turn_index, None)
        if row is None:
            continue
        strategy = "independent" if row.assisted else action.strategy
        recommendations.append(f"Q{row.turn_index}: {_STRATEGIES[strategy]}")
        if len(recommendations) == 3:
            break
    report.recommendations = list(dict.fromkeys(recommendations + report.recommendations))[:5]
    return report


def build_feedback_graph(turn_runner=run_feedback_agent):
    async def assess(state: EvidenceState) -> dict:
        content = await turn_runner(
            payload=state["payload"], meta=state.get("meta"), user_id=state.get("user_id")
        )
        return {"report": content.model_dump()}

    graph = StateGraph(EvidenceState)
    graph.add_node("assess", assess)
    graph.add_edge(START, "assess")
    graph.add_edge("assess", END)
    return graph.compile()
