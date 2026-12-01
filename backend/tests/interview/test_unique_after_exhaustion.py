"""Fallback questions stay unique after the bank and the probe frames are used up."""

from app.agents.interviewer import (
    _PROBE_FRAMES,
    TurnDecision,
    _fallback_unique_question,
    force_unique_decision,
)


def _payload(asked: list[str], *, bank: list[dict] | None = None) -> dict:
    return {
        "programming_track": False,
        "domain_profile": {"category": "business", "uses_code": False},
        "asked_questions": asked,
        "question_bank": bank or [],
        "remaining_areas": [],
        "current_area": "Payments",
        "questions_remaining": 4,
    }


def test_adversarial_asked_list_never_repeats():
    bank = [
        {"area": "Payments", "question": "How do you reconcile a ledger?"},
        {"area": "Payments", "question": "What happens when a chargeback arrives?"},
    ]
    asked = [row["question"] for row in bank]
    asked.append("Walk me through a time you used Payments in a real project — what broke?")
    question, area = _fallback_unique_question(_payload(asked, bank=bank))
    assert area == "Payments"
    assert question not in asked
    assert "Payments" in question
    assert "ledger" not in question.lower()


def test_template_frames_rotate_without_repeat():
    asked: list[str] = []
    seen: list[str] = []
    for _ in range(len(_PROBE_FRAMES)):
        question, _area = _fallback_unique_question(_payload(asked))
        assert question not in seen
        seen.append(question)
        asked.append(question)
    assert len(set(seen)) == 12


def test_completes_only_when_all_frames_used():
    asked = [frame.format(area="Payments") for frame in _PROBE_FRAMES]
    assert _fallback_unique_question(_payload(asked)) is None
    decision = force_unique_decision(
        TurnDecision(
            evaluation={"coverage": "partial", "strengths": [], "gaps": []},
            decision="follow_up",
            next_question="How do you reconcile a ledger?",
            question_area="Payments",
        ),
        _payload(asked),
    )
    assert decision.decision == "complete"
    assert decision.next_question == ""
