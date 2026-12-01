"""Keep a coach reply aligned with the action chosen before the model call."""

from app.core.logging import get_logger

log = get_logger(__name__)


def guard_coach_reply(
    llm_reply: str,
    *,
    action: dict,
    coach_ctx: dict,
    last_assistant: str,
) -> tuple[str, str]:
    """Return the reply the candidate should see, and why it was kept or replaced."""
    from app.agents.onboarding import (
        _last_ask_targets_locked_topic,
        _question_fingerprint,
        coach_action_requires_deterministic_reply,
        continue_topic_reply,
        ensure_nonempty_reply,
        render_coach_action_reply,
        skip_move_on_reply,
    )

    chosen = str((action or {}).get("action") or "")
    ctx = coach_ctx or {}
    raw = (llm_reply or "").strip()

    if coach_action_requires_deterministic_reply(chosen):
        final = ensure_nonempty_reply(
            render_coach_action_reply(chosen, coach_context=ctx),
            coach_context=ctx,
        )
        reason = "replaced_requires_deterministic"
    elif not raw:
        final = ensure_nonempty_reply("", coach_context=ctx)
        reason = "replaced_empty"
    elif last_assistant and _question_fingerprint(raw) == _question_fingerprint(last_assistant):
        final = continue_topic_reply(ctx) or ensure_nonempty_reply("", coach_context=ctx)
        reason = "replaced_repeat"
    elif chosen in {"advance", "change_topic"} and _last_ask_targets_locked_topic(
        {**ctx, "last_assistant_question": raw}
    ):
        final = skip_move_on_reply(ctx)
        reason = "replaced_off_action"
    else:
        final = raw
        reason = "llm_ok"

    log.info("coach_reply_guard", module="onboarding.coach_state", reason=reason, action=chosen)
    return final, reason
