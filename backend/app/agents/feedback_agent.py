from typing import Literal, TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app.agents.user_identity import coerce_user_id
from app.gateway.structured import structured_completion
from app.llm.prompts import section_text

EVIDENCE_PROMPT = """You are InterviewCopilot's evidence extractor. For each question-answer
pair in a completed interview, extract evidence.

Rules:
- coverage: how completely the answer addresses the question (none/partial/good/excellent).
- observation: one factual sentence about what the answer demonstrated or missed.
- evidence_excerpt: a SHORT verbatim quote from the answer supporting the observation
  (empty string if the answer gave nothing quotable).
- Ground everything in the actual transcript. Never invent answers or claims.
- The transcript contains ONLY submitted answers. Never invent answers for skipped
  questions, and never treat unanswered questions as incorrect.
"""

ASSESS_PROMPT = """You are InterviewCopilot's assessment writer. Using the extracted
evidence and the interview brief's competencies, produce the feedback report.

Rules:
- competency_assessments: one entry per brief competency. Only mark ASSESSED when real
  evidence exists; topics never probed are NOT_ASSESSED, and questions outside the brief's
  competencies go to unassessed_topics. Scores must reflect evidence, not potential.
- level: weak / developing / solid / strong (null when not ASSESSED).
- strengths and improvement_areas: concrete, grounded in the transcript.
- recommendations: 3-5 specific practice actions for the student.
- summary_overview: 2-3 sentences a student would find fair and useful.
- Early exits are normal: evaluate only the submitted answers provided. Do not
  penalize unanswered remaining questions as wrong — list never-probed topics under
  unassessed_topics instead.
- STRICT interview: treat every answer as unassisted evidence.
- GUIDED interview: when a transcript turn has assisted=true, do NOT treat that
  answer as independent mastery — note it as coached evidence in observations
  and do not inflate competency levels from assisted turns alone.
"""

EVIDENCE_PROMPT = section_text("feedback", "default")
ASSESS_PROMPT = section_text("feedback", "assess")


class QuestionEvidence(BaseModel):
    turn_index: int
    coverage: Literal["none", "partial", "good", "excellent"]
    observation: str
    evidence_excerpt: str = ""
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


async def run_feedback_agent(
    *, payload: dict, meta: dict | None = None, user_id: UUID | None = None
) -> FeedbackReportContent:
    # Background worker — shared client; still two steps (evidence → assess).
    from app.llm.safety import wrap_untrusted

    meta = {**(meta or {}), "agent": "feedback"}
    caller_user_id = user_id or coerce_user_id((meta or {}).get("user_id"))
    safe_payload = dict(payload)
    for key in ("answer", "transcript", "resume_text"):
        if isinstance(safe_payload.get(key), str) and safe_payload[key]:
            safe_payload[key] = wrap_untrusted(key, safe_payload[key])
    evidence = await structured_completion(
        system=EVIDENCE_PROMPT,
        user_payload=safe_payload,
        schema=_EvidenceList,
        meta=meta,
        max_tokens=900,
        timeout_s=45.0,
        user_id=caller_user_id,
    )
    return await structured_completion(
        system=ASSESS_PROMPT,
        user_payload={**safe_payload, "extracted_evidence": evidence.model_dump()["items"]},
        schema=FeedbackReportContent,
        meta=meta,
        max_tokens=1200,
        timeout_s=45.0,
        user_id=caller_user_id,
    )


class _EvidenceItem(BaseModel):
    turn_index: int = 0
    coverage: Literal["none", "partial", "good", "excellent"] = "none"
    observation: str = ""
    evidence_excerpt: str = ""


class _EvidenceList(BaseModel):
    items: list[_EvidenceItem] = Field(default_factory=list)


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
