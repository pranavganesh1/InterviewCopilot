"""Interviewer payload hides the bar and shows neighbours."""

from app.interview.agenda import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptEdge, ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence
from app.interview.turn_engine import build_payload


def _graph():
    nodes = [
        ConceptNode(id=f"n{i}", name=f"Topic {i}", area=f"Topic {i}", bar_depth=2, weight=1)
        for i in range(6)
    ]
    nodes[0] = ConceptNode(id="arrays", name="Arrays", area="Arrays", bar_depth=3, weight=2)
    nodes[1] = ConceptNode(
        id="two", name="Two pointers", area="Two pointers", bar_depth=2, weight=1
    )
    return ConceptGraph(
        nodes=nodes,
        edges=[ConceptEdge(source="arrays", target="two", relation="prerequisite")],
    )


def test_payload_hides_bar_numbers():
    payload = build_payload(
        graph=_graph(),
        states={"arrays": ConceptConfidence(concept_id="arrays", attempts=1, confidence=0.2)},
        agenda=Agenda(
            entries=[AgendaEntry(concept_id="two", reason="bar", priority=1)],
            time_budget_min=60,
            opening_concept_id="arrays",
            created_from="graph",
        ),
        turns=[],
        last_answer="hello",
        mode="strict",
        persona_id=None,
        time_left_ratio=0.5,
        remaining_turns=4,
        candidate_snapshot={},
        relevant_experience=[],
        nudges=["must cover before wrap-up: Heaps"],
        current_id="arrays",
    )
    assert "bar_depth" not in str(payload)
    assert payload["current_concept"]["core_for_this_role"] is True


def test_payload_includes_neighbours_and_nudges():
    payload = build_payload(
        graph=_graph(),
        states={},
        agenda=Agenda(
            entries=[AgendaEntry(concept_id="two", reason="bar", priority=1)],
            time_budget_min=60,
            opening_concept_id="arrays",
            created_from="graph",
        ),
        turns=[],
        last_answer="",
        mode="strict",
        persona_id=None,
        time_left_ratio=0.2,
        remaining_turns=2,
        candidate_snapshot={},
        relevant_experience=["built a cache"],
        nudges=["must cover before wrap-up: Heaps"],
        current_id="arrays",
    )
    assert payload["current_concept"]["neighbours"][0]["relation"] == "prerequisite"
    assert payload["nudges"][0].startswith("must cover")
    assert payload["relevant_experience"] == ["built a cache"]
