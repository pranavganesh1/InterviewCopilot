"""Length policy v1. Confidence is not an input to the stop."""

from types import SimpleNamespace

from app.interview.length_policy import (
    bounds_for,
    choose_stop,
    coverage_status,
    evidence_met,
    independent_counts,
    make_policy,
    schedule,
    wrap_buffer_minutes,
)


def _turn(area, *, assisted=False, move=None, answer="answered"):
    return SimpleNamespace(
        question_area=area, assisted=assisted, move=move, answer=answer, evaluation_coverage="good"
    )


def _policy():
    return make_policy(
        {
            "competencies": [
                {"name": "Arrays", "importance": "core"},
                {"name": "Graphs", "importance": "important"},
            ]
        },
        60,
        hard_ceiling=15,
    )


def test_bounds_respect_the_existing_ceiling():
    assert bounds_for(60, hard_ceiling=15) == (6, 15)
    assert bounds_for(20, hard_ceiling=15) == (4, 8)
    assert bounds_for(90, hard_ceiling=1) == (1, 1)


def test_wrap_buffer_follows_duration():
    assert wrap_buffer_minutes(20) == 2
    assert wrap_buffer_minutes(60) == 6
    assert wrap_buffer_minutes(90) == 8


def test_schedule_leaves_the_overflow_unscheduled():
    brief = {
        "competencies": [
            {"name": f"C{i}", "importance": "nice_to_have" if i > 2 else "core"} for i in range(12)
        ]
    }
    scheduled, deferred = schedule(brief, 8)
    assert len(scheduled) == 8
    assert len(deferred) == 4
    assert scheduled[0].startswith("C")


def test_turn_cap_is_not_sufficient_evidence():
    policy = _policy()
    turns = [_turn("Arrays"), _turn("Arrays", assisted=True), _turn("Arrays", move="coach")]
    assert independent_counts(turns, policy["scheduled"])["Arrays"] == 1
    assert evidence_met(policy, turns) is False


def test_six_turns_stay_six_counts():
    policy = make_policy(
        {
            "competencies": [
                {"name": "A", "importance": "core"},
                {"name": "B", "importance": "core"},
                {"name": "C", "importance": "core"},
                {"name": "D", "importance": "core"},
            ]
        },
        60,
        hard_ceiling=16,
    )
    turns = [
        _turn("A"),
        _turn("A"),
        _turn("B"),
        _turn("B"),
        _turn("C"),
        _turn("D"),
    ]
    counts = independent_counts(turns, policy["scheduled"])
    assert sum(counts.values()) == 6
    assert evidence_met(policy, turns) is False
    assert coverage_status(policy, turns) == "PARTIAL"


def test_evidence_and_pool_are_different_reasons():
    policy = _policy()
    # Two independent answers on each scheduled competency, at least n_min.
    turns = [_turn("Arrays"), _turn("Arrays"), _turn("Graphs"), _turn("Graphs")]
    # n_min for 60 minutes capped at 15 is 6, so four answers are not enough.
    assert evidence_met(policy, turns) is False
    assert (
        choose_stop(minutes_left=30, policy=policy, turns=turns, pool_empty=True)
        == "pool_exhausted"
    )
    enough = turns + [_turn("Arrays"), _turn("Graphs")]
    assert evidence_met(policy, enough) is True
    assert choose_stop(minutes_left=30, policy=policy, turns=enough, pool_empty=True) == "evidence"


def test_time_stop_can_still_be_complete():
    policy = _policy()
    turns = [
        _turn("Arrays"),
        _turn("Arrays"),
        _turn("Graphs"),
        _turn("Graphs"),
        _turn("Arrays"),
        _turn("Graphs"),
    ]
    assert choose_stop(minutes_left=2, policy=policy, turns=turns, pool_empty=False) == "time"
    assert coverage_status(policy, turns) == "COMPLETE"


def test_confidence_cutoff_cannot_move_the_stop():
    policy = _policy()
    turns = [_turn("Arrays")]
    first = choose_stop(minutes_left=40, policy=policy, turns=turns, pool_empty=False)
    policy["confidence_cutoff"] = 0.6
    assert choose_stop(minutes_left=40, policy=policy, turns=turns, pool_empty=False) == first
