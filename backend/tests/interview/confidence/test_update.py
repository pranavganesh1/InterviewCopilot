"""Pinned confidence numbers."""

import math

from app.interview.confidence import (
    ConceptConfidence,
    ConceptUpdate,
    apply_update,
    apply_updates,
)


def _fresh() -> ConceptConfidence:
    return ConceptConfidence(concept_id="arrays")


def _upd(**kwargs) -> ConceptUpdate:
    base = {"concept_id": "arrays", "demonstrated_depth": 3, "evidence_quote": "two pointers"}
    base.update(kwargs)
    return ConceptUpdate(**base)


def test_first_evidenced_depth3():
    state = apply_update(
        _fresh(), _upd(), turn_index=1, answer="I would use two pointers here", assisted=False
    )
    assert state.depth_estimate == 3.0
    assert abs(state.confidence - (1 - math.exp(-1 / 1.5))) < 1e-3


def test_vague_caps_depth_and_low_weight():
    state = apply_update(
        _fresh(),
        _upd(vague=True, evidence_quote=""),
        turn_index=1,
        answer="it depends, generally better",
        assisted=False,
    )
    assert state.depth_estimate == 1.0
    assert abs(state.confidence - 0.2343) < 1e-3


def test_three_vague_answers_stay_low():
    state = _fresh()
    for index in range(3):
        state = apply_update(
            state,
            _upd(vague=True, evidence_quote=""),
            turn_index=index,
            answer="sort of the usual approach",
            assisted=False,
        )
    assert state.confidence < 0.6
    assert state.depth_estimate <= 1


def test_unquoted_weight():
    state = apply_update(
        _fresh(),
        _upd(evidence_quote=""),
        turn_index=1,
        answer="a real walk-through",
        assisted=False,
    )
    assert state.evidence[-1].weight == 0.6


def test_quote_not_in_answer_counts_as_unquoted():
    state = apply_update(
        _fresh(),
        _upd(evidence_quote="binary search"),
        turn_index=1,
        answer="I loop from both ends",
        assisted=False,
    )
    assert state.evidence[-1].weight == 0.6


def test_assisted_halves_weight():
    state = apply_update(
        _fresh(), _upd(), turn_index=1, answer="two pointers from each end", assisted=True
    )
    assert state.evidence[-1].weight == 0.5


def test_contradiction_penalty():
    first = apply_update(_fresh(), _upd(), turn_index=1, answer="two pointers", assisted=False)
    second = apply_update(
        first,
        _upd(contradiction=True, demonstrated_depth=3),
        turn_index=2,
        answer="two pointers again",
        assisted=False,
    )
    expected = min(0.95, 1 - math.exp(-2 / 1.5)) * 0.7
    assert abs(second.confidence - expected) < 1e-3
    assert first.confidence > 0


def test_confidence_capped_095():
    state = _fresh()
    for index in range(12):
        state = apply_update(
            state, _upd(), turn_index=index, answer="two pointers each time", assisted=False
        )
    assert state.confidence == 0.95


def test_evidence_list_keeps_last_6():
    state = _fresh()
    for index in range(8):
        state = apply_update(state, _upd(), turn_index=index, answer="two pointers", assisted=False)
    assert len(state.evidence) == 6
    assert state.evidence[0].turn_index == 2


def test_apply_updates_creates_unknown():
    states = apply_updates(
        {}, [_upd(concept_id="trees")], turn_index=0, answer="two pointers", assisted=False
    )
    assert "trees" in states
