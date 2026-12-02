"""Revision spacing and track injection."""

from datetime import UTC, datetime, timedelta

from app.interview.agenda import build_agenda
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.revision import (
    DueConcept,
    choose_track,
    for_dashboard,
    next_review,
)


def test_intervals_progression():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    expected = [1, 3, 7, 14, 14]
    step = 0
    for days in expected:
        due, step = next_review(0.4, 1.0, step, now)
        assert due == now + timedelta(days=days)


def test_strong_clears_schedule():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    due, step = next_review(0.8, 2.5, 3, now)
    assert due is None
    assert step == 0


def test_due_injected_as_revision_entries():
    assert choose_track("array", "t1", [{"id": "t1", "archived": False, "keys": {"array"}}]) == "t1"
    graph = ConceptGraph(
        nodes=[ConceptNode(id="arrays", name="Arrays", area="Backend", bar_depth=2, origin="flat")],
        edges=[],
        is_flat=True,
    )
    agenda = build_agenda(
        graph,
        duration_minutes=30,
        weak_concept_keys=[],
        project_defense=False,
        revision_due_keys=["array"],
        persona_id=None,
        seed="revision",
    )
    assert any(entry.reason == "revision_due" for entry in agenda.entries)


def test_archived_track_skipped():
    archived = [{"id": "old", "archived": True, "keys": {"array"}}]
    assert choose_track("array", "old", archived) is None
    both = [
        {"id": "old", "archived": True, "keys": {"array"}},
        {"id": "live", "archived": False, "keys": {"array"}},
    ]
    assert choose_track("array", "old", both) == "live"


def test_dashboard_card():
    now = datetime(2026, 1, 1, tzinfo=UTC)
    items = [DueConcept(concept=f"c{index}", track_id="t1", due_at=now) for index in range(6)]
    shown = for_dashboard(items)
    assert len(shown) == 5
    assert shown[0].concept == "c0"
