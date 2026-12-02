"""Concept keys, graph checks, neighbours, and flat fallbacks."""

import pytest
from pydantic import ValidationError

from app.interview.concept_graph import (
    ConceptEdge,
    ConceptGraph,
    ConceptNode,
    concept_key,
    flat_graph_from_brief,
    neighbours,
    resolve_or_add,
)


@pytest.mark.parametrize(
    ("left", "right"),
    [
        ("Two-Pointers", "two pointer"),
        ("two pointers", "two pointer"),
        ("Hash-Maps", "hash map"),
        ("Sliding Window", "sliding window"),
        ("Arrays", "array"),
        ("BFS", "bfs"),
    ],
)
def test_concept_key_normalises_variants(left, right):
    assert concept_key(left) == concept_key(right) == right


def _node(node_id: str, name: str, *, origin: str = "flat", bar: int = 2) -> ConceptNode:
    return ConceptNode(id=node_id, name=name, area=name, bar_depth=bar, origin=origin)  # type: ignore[arg-type]


def test_graph_drops_dangling_edges():
    graph = ConceptGraph(
        nodes=[_node("a", "Arrays"), _node("b", "Two pointers")],
        edges=[
            ConceptEdge(source="a", target="b", relation="prerequisite"),
            ConceptEdge(source="a", target="missing", relation="related"),
        ],
        is_flat=True,
    )
    assert len(graph.edges) == 1
    assert graph.edges[0].target == "b"


def test_graph_rejects_duplicate_ids():
    with pytest.raises(ValidationError):
        ConceptGraph(
            nodes=[_node("a", "Arrays"), _node("a", "Arrays again")],
            is_flat=True,
        )


def test_neighbours_both_directions_with_relation():
    graph = ConceptGraph(
        nodes=[_node("a", "Arrays"), _node("b", "Two pointers")],
        edges=[ConceptEdge(source="a", target="b", relation="prerequisite")],
        is_flat=True,
    )
    assert neighbours(graph, "a") == [(graph.nodes[1], "prerequisite")]
    assert neighbours(graph, "b") == [(graph.nodes[0], "builds_on")]


def test_flat_graph_from_brief_has_area_nodes_and_seeds():
    graph = flat_graph_from_brief(
        {
            "question_areas": [{"topic": "Hashmaps"}],
            "question_bank": [
                {"area": "Hashmaps", "question": "How do you handle collisions?"},
                {"area": "Graphs", "question": "What is BFS?"},
            ],
        }
    )
    assert graph.is_flat is True
    assert graph.edges == []
    assert graph.nodes[0].origin == "flat"
    assert graph.nodes[0].bar_depth == 2
    assert graph.nodes[0].seed_questions == ["How do you handle collisions?"]


def test_resolve_existing_by_key():
    graph = ConceptGraph(nodes=[_node("two-pointer", "Two Pointers")], is_flat=True)
    updated, node, added = resolve_or_add(graph, "two pointer")
    assert added is False
    assert node.id == "two-pointer"
    assert updated is graph


def test_resolve_adds_dynamic_node_bar_zero():
    graph = ConceptGraph(nodes=[_node("a", "Arrays")], is_flat=True)
    updated, node, added = resolve_or_add(graph, "Bloom filters", area="Hashing")
    assert added is True
    assert node.bar_depth == 0
    assert node.origin == "dynamic"
    assert len(updated.nodes) == 2
