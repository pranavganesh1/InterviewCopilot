"""Deterministic stand-ins used when a phase exhausts its ladder."""

from app.core.config import get_settings


def interview_turn_fallback(payload: dict):
    """Score from answer length and serve an unused question, or complete."""
    from app.agents.interviewer import AnswerEvaluation, TurnDecision, _fallback_unique_question

    answer = str(payload.get("last_answer") or "").strip()
    min_chars = int(get_settings().eval_min_answer_chars)
    coverage = "partial" if len(answer) >= min_chars else "none"
    evaluation = AnswerEvaluation(
        coverage=coverage,
        strengths=[],
        gaps=[],
        expected_answer_explanation="",
    )
    area = (
        str(payload.get("current_area") or payload.get("question_area") or "").strip() or "General"
    )
    forced = _fallback_unique_question(payload, area)
    if forced is None:
        return TurnDecision(
            evaluation=evaluation,
            decision="complete",
            next_question="",
            question_area=area,
            notes_for_report="deterministic_fallback",
        )
    question, used_area = forced
    return TurnDecision(
        evaluation=evaluation,
        decision="follow_up",
        next_question=question,
        question_area=used_area or area,
        notes_for_report="deterministic_fallback",
    )


def onboarding_reply_fallback(action_ctx: dict) -> dict:
    """Rule reply for the action already chosen. Never empty."""
    from app.agents.onboarding import (
        decide_conversational_action,
        ensure_nonempty_reply,
        render_coach_action_reply,
    )

    message = str(action_ctx.get("message") or "")
    coach = (
        action_ctx.get("coach_context") if isinstance(action_ctx.get("coach_context"), dict) else {}
    )
    summary = (
        action_ctx.get("vault_summary") if isinstance(action_ctx.get("vault_summary"), list) else []
    )
    mode = str(action_ctx.get("mode") or "guided")
    decided = decide_conversational_action(message, coach_context=coach, mode=mode)
    reply = render_coach_action_reply(
        str(decided.get("action") or "advance"),
        coach_context=coach,
        vault_summary=summary,
        mode=mode,
    )
    reply = ensure_nonempty_reply(reply, vault_summary=summary, coach_context=coach)
    phase = str(action_ctx.get("phase") or "profile")
    if phase not in ("profile", "goals", "ready"):
        phase = "profile"
    return {
        "reply": reply,
        "phase": phase,
        "extracted_items": [],
        "show_goal_menu": False,
        "onboarding_complete": False,
    }


def assistance_fallback(question_kind: str, level: int) -> str:
    """Static hint. Level 1 is the smallest nudge; level 5 is still not a transcript."""
    hints = {
        1: "Name the idea this question is aiming at before you try to solve it.",
        2: "Say which concept fits and why, without writing the final answer.",
        3: "Split it into the input, the step you repeat, and the result you return.",
        4: "Write the function signature and leave the core step as a TODO you can explain.",
        5: "Handle the empty case, then the main case, then one edge case.",
    }
    kind = "coding" if str(question_kind).lower() == "coding" else "conceptual"
    step = hints.get(max(1, min(int(level or 1), 5)), hints[1])
    return f"{step} ({kind})"
