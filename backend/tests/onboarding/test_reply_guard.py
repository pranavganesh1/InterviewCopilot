"""Coach replies are replaced when they ignore the action chosen before the model call."""

from app.onboarding.coach_state import guard_coach_reply


def test_replaced_requires_deterministic():
    ctx = {"current_topic": "SQL", "focus_kind": "skill", "focus_locked": True}
    reply, reason = guard_coach_reply(
        "Here is a long model answer that should not be shown.",
        action={"action": "simplify", "reason": "uncertain"},
        coach_ctx=ctx,
        last_assistant="How have you used SQL?",
    )
    assert reason == "replaced_requires_deterministic"
    assert "SQL" in reply
    assert "long model answer" not in reply


def test_replaced_repeat():
    last = "What was the hardest part of the payments service?"
    ctx = {
        "current_topic": "Payments",
        "focus_kind": "project",
        "focus_locked": True,
        "last_assistant_question": last,
        "asked_questions": [last],
    }
    reply, reason = guard_coach_reply(
        last,
        action={"action": "advance", "reason": "default"},
        coach_ctx=ctx,
        last_assistant=last,
    )
    assert reason == "replaced_repeat"
    assert reply.strip()
    assert reply != last


def test_replaced_empty():
    reply, reason = guard_coach_reply(
        "   ",
        action={"action": "advance", "reason": "default"},
        coach_ctx={"current_topic": "Graphs"},
        last_assistant="Where did you use graphs?",
    )
    assert reason == "replaced_empty"
    assert reply.strip()


def test_replaced_off_action():
    ctx = {"current_topic": "SQL", "focus_kind": "skill", "focus_locked": True}
    reply, reason = guard_coach_reply(
        "Can you tell me more about how you used SQL on that job?",
        action={"action": "advance", "reason": "subject_shift"},
        coach_ctx=ctx,
        last_assistant="What project should we discuss next?",
    )
    assert reason == "replaced_off_action"
    assert "SQL" not in reply or "move on" in reply.lower()


def test_llm_reply_kept_when_consistent():
    reply, reason = guard_coach_reply(
        "What would you like to explore next from your internship?",
        action={"action": "advance", "reason": "default"},
        coach_ctx={"current_topic": "SQL", "focus_locked": True},
        last_assistant="How did the internship start?",
    )
    assert reason == "llm_ok"
    assert reply == "What would you like to explore next from your internship?"
