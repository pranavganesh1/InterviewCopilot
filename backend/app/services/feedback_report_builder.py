"""Build a consolidated feedback report from persisted per-turn evaluations.

Used as the reliable base for final reports (and as a fallback when the LLM
feedback agent is unavailable). Only submitted answers are assessed.
This builder never reads session.hire_signal or any admin verdict field.
"""

from __future__ import annotations

from collections import Counter

from app.agents.feedback_agent import (
    AssessedCompetency,
    FeedbackReportContent,
    QuestionEvidence,
)
from app.agents.question_quality import AI_REVIEWED_NOT_EXECUTED
from app.interview.coding import normalize_complexity
from app.models.interview import InterviewSession, SessionTurn

_COVERAGE_RANK = {"none": 0, "partial": 1, "good": 2, "excellent": 3}
_COVERAGE_SCORE = {"none": 0, "partial": 50, "good": 75, "excellent": 100}
_LEVEL_FROM_COVERAGE = {
    "none": "weak",
    "partial": "developing",
    "good": "solid",
    "excellent": "strong",
}


def performance_level_from_score(score: int | None) -> str:
    if score is None:
        return "Not assessed"
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Strong"
    if score >= 50:
        return "Developing"
    return "Needs improvement"


def _apply_question_meta(row: dict, turn: SessionTurn) -> None:
    detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
    meta = detail.get("question_meta") if isinstance(detail.get("question_meta"), dict) else {}
    options = list(meta.get("options") or [])
    if (turn.question_type or "") == "mcq" and options:
        try:
            chosen = int(str(turn.answer or "").strip())
        except (TypeError, ValueError):
            chosen = -1
        row["chosen_option"] = (
            options[chosen] if 0 <= chosen < len(options) else str(turn.answer or "")
        )
        correct = meta.get("correct_index")
        if isinstance(correct, int) and 0 <= correct < len(options):
            row["correct_option"] = options[correct]
        if meta.get("explanation"):
            row["explanation"] = meta["explanation"]
    if meta.get("code_snippet"):
        row["code_snippet"] = meta["code_snippet"]
    if meta.get("scenario"):
        row["scenario"] = meta["scenario"]
    if meta.get("expected_value") is not None:
        row["expected_value"] = meta["expected_value"]
        row["unit"] = meta.get("unit") or ""


def _saved_assessment(turn: SessionTurn, excerpt: str = "") -> QuestionEvidence:
    """Only a literal answer span can be supplied by the report agent."""
    answer = turn.answer or ""
    if not excerpt.strip() or len(excerpt) > 240 or excerpt not in answer:
        excerpt = answer.strip()[:240]
    start = answer.index(excerpt)
    detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
    coverage = (turn.evaluation_coverage or "").strip().lower()
    assessed = coverage in _COVERAGE_SCORE
    level = getattr(turn, "assistance_level", None) or 0
    assisted = bool(
        getattr(turn, "assisted", False) or level > 0 or getattr(turn, "move", None) == "coach"
    )
    strengths = [str(s) for s in turn.evaluation_strengths or [] if s] if assessed else []
    gaps = [str(g) for g in turn.evaluation_gaps or [] if g] if assessed else []
    if not assessed:
        observation = "Answer recorded. No saved evaluation is available."
    else:
        observation = " ".join(strengths[:1] + gaps[:1]) or "Submitted answer recorded."
    if assisted:
        observation = f"Coached answer. {observation}"
    return QuestionEvidence(
        turn_index=turn.turn_index,
        turn_id=str(turn.id) if getattr(turn, "id", None) else None,
        coverage=coverage if assessed else "none",
        assessed=assessed,
        assisted=assisted,
        assistance_level=level,
        observation=observation[:400],
        evidence_excerpt=excerpt,
        excerpt_start=start,
        excerpt_end=start + len(excerpt),
        question=turn.question or "",
        answer=answer,
        strengths=strengths,
        gaps=gaps,
        expected_answer_explanation=str(detail.get("expected_answer_explanation") or ""),
        corrected_code=str(detail.get("corrected_code") or ""),
        time_complexity=normalize_complexity(detail.get("time_complexity")),
        space_complexity=normalize_complexity(detail.get("space_complexity")),
        score=None if assisted else _COVERAGE_SCORE.get(coverage),
    )


def _submitted(turns: list[SessionTurn]) -> list[SessionTurn]:
    return sorted((t for t in turns if (t.answer or "").strip()), key=lambda t: t.turn_index)


def enrich_assessments_with_turns(content: dict, answered_turns: list[SessionTurn]) -> dict:
    """Iterate SQL turns, never model rows. Discard ambiguous and foreign citations."""
    candidates = [
        item
        for item in content.get("question_assessments") or []
        if isinstance(item, dict) and type(item.get("turn_index")) is int
    ]
    counts = Counter(row["turn_index"] for row in candidates)
    excerpts = {
        item["turn_index"]: item["evidence_excerpt"]
        for item in candidates
        if counts[item["turn_index"]] == 1 and isinstance(item.get("evidence_excerpt"), str)
    }
    enriched = []
    for turn in _submitted(answered_turns):
        row = _saved_assessment(turn, excerpts.get(turn.turn_index, "")).model_dump()
        detail = turn.evaluation_detail if isinstance(turn.evaluation_detail, dict) else {}
        if detail.get("executed") is False or (turn.question_type or "").lower() == "coding":
            row["executed"] = False
            row["review_label"] = AI_REVIEWED_NOT_EXECUTED
        _apply_question_meta(row, turn)
        enriched.append(row)
    content = {**content, "question_assessments": enriched}
    if any(r.get("executed") is False for r in enriched):
        content["coding_review_note"] = AI_REVIEWED_NOT_EXECUTED
    return content


def build_report_from_saved_evaluations(
    *,
    session: InterviewSession,
    answered_turns: list[SessionTurn],
    brief_content: dict | None,
    max_turns: int,
) -> FeedbackReportContent:
    brief = brief_content or {}
    competencies = brief.get("competencies") or []
    question_areas = [
        qa.get("topic") for qa in (brief.get("question_areas") or []) if qa.get("topic")
    ]

    submitted = _submitted(answered_turns)
    assessments = [_saved_assessment(t) for t in submitted]
    independent = [a for a in assessments if a.assessed and not a.assisted]
    strengths = [s for a in independent for s in a.strengths]
    gaps = [g for a in independent for g in a.gaps]
    assessed_areas = {
        (turn.question_area or "").casefold()
        for turn, row in zip(submitted, assessments, strict=True)
        if row.assessed and not row.assisted
    }
    unassessed = [a for a in question_areas if a.casefold() not in assessed_areas]
    if not assessments:
        coverage_status = "MINIMAL"
        summary = (
            "This interview ended before any answers were submitted. "
            "No question-level evidence was available to assess."
        )
    else:
        coverage_status = "MINIMAL"
        if independent:
            avg = sum(_COVERAGE_RANK[a.coverage] for a in independent) / len(independent)
            if len(independent) >= max_turns and avg >= 2:
                coverage_status = "COMPLETE"
            elif avg >= 1:
                coverage_status = "PARTIAL"
        summary = (
            f"Received {len(assessments)} submitted answers. "
            f"{len(independent)} had an independent evaluation, "
            f"{sum(a.assisted for a in assessments)} used coaching. "
            "Ungraded answers are excluded from scoring."
        )

    # Deduplicate while preserving order.
    def _uniq(items: list[str], limit: int = 8) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for item in items:
            key = item.strip()
            if not key or key.lower() in seen:
                continue
            seen.add(key.lower())
            out.append(key)
            if len(out) >= limit:
                break
        return out

    strengths_u = _uniq(strengths)
    gaps_u = _uniq(gaps)

    competency_rows: list[AssessedCompetency] = []
    for comp in competencies:
        name = comp.get("name") if isinstance(comp, dict) else None
        if not name:
            continue
        # A term merely appearing in a question is not evidence for that competency.
        related = [
            row
            for turn, row in zip(submitted, assessments, strict=True)
            if (turn.question_area or "").strip().casefold() == name.strip().casefold()
        ]
        independent_rows = [a for a in related if a.assessed and not a.assisted]
        if not independent_rows:
            competency_rows.append(
                AssessedCompetency(
                    competency_name=name,
                    assessment_status="INSUFFICIENT_EVIDENCE" if related else "NOT_ASSESSED",
                    observation=(
                        "No independently graded answer in this area."
                        if related
                        else "No directly matched question in this session."
                    ),
                    confidence="LOW",
                )
            )
            continue
        latest = independent_rows[-1]
        competency_rows.append(
            AssessedCompetency(
                competency_name=name,
                assessment_status="ASSESSED",
                level=_LEVEL_FROM_COVERAGE[latest.coverage],
                observation=f"Independent answer (Q{latest.turn_index}): {latest.observation}",
                confidence="MEDIUM" if len(independent_rows) > 1 else "LOW",
            )
        )

    recommendations = [f"Revisit Q{a.turn_index} without hints." for a in assessments if a.assisted]
    recommendations.extend(f"Practise this gap: {gap}" for gap in gaps_u[:3])
    if unassessed:
        recommendations.append(f"Next session: cover {', '.join(unassessed[:3])}.")
    if not recommendations:
        recommendations.append("Try a different question on this track without hints.")

    return FeedbackReportContent(
        session_mode=session.mode if session.mode in ("strict", "guided") else "strict",
        summary_overview=summary,
        coverage_status=coverage_status,  # type: ignore[arg-type]
        question_assessments=assessments,
        competency_assessments=competency_rows,
        strengths=strengths_u,
        improvement_areas=gaps_u,
        unassessed_topics=unassessed,
        recommendations=_uniq(recommendations, limit=5),
    )
