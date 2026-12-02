"""Stall questions prefer an unused seed."""

from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.turn_engine import seed_question


def test_seed_then_template():
    nodes = [
        ConceptNode(
            id="arrays",
            name="Arrays",
            area="Arrays",
            bar_depth=2,
            weight=1,
            seed_questions=["Why is access O(1)?"],
            probes=["a resize"],
        )
    ]
    nodes.extend(
        ConceptNode(id=f"n{i}", name=f"Topic {i}", area="Arrays", bar_depth=2, weight=1)
        for i in range(5)
    )
    graph = ConceptGraph(nodes=nodes, edges=[])
    assert seed_question(graph, "arrays", []) == "Why is access O(1)?"
    assert "resize" in seed_question(graph, "arrays", ["Why is access O(1)?"]).lower()
    assert (
        "example"
        in seed_question(
            graph, "arrays", ["Why is access O(1)?", "Can you walk through a resize?"]
        ).lower()
    )
