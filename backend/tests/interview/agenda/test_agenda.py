"""Agenda priority, opening choice, and move guards."""

from app.interview.agenda import build_agenda, guard_move, nudges
from app.interview.concept_graph import ConceptEdge, ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence


def _node(node_id: str, name: str, *, bar: int = 2, weight: float = 1.0) -> ConceptNode:
    return ConceptNode(id=node_id, name=name, area=name, bar_depth=bar, weight=weight)


def _graph(*nodes: ConceptNode, edges=None, flat: bool = False) -> ConceptGraph:
    return ConceptGraph(nodes=list(nodes), edges=edges or [], is_flat=flat)


def _nodes() -> list[ConceptNode]:
    return [
        _node("arrays", "Arrays"),
        _node("two", "Two pointers"),
        _node("hash", "Hash maps"),
        _node("trees", "Trees"),
        _node("graphs", "Graphs"),
        _node("heap", "Heaps", bar=3, weight=3),
    ]


def test_agenda_priorities_bar_weak_revision():
    fillers = [_node(f"x{index}", f"Extra {index}", bar=0) for index in range(9)]
    graph = _graph(*_nodes(), *fillers)
    agenda = build_agenda(
        graph,
        duration_minutes=60,
        weak_concept_keys=["two pointer"],
        project_defense=False,
        revision_due_keys=["hash map"],
        persona_id=None,
        seed="session-1",
    )
    by_id = {entry.concept_id: entry for entry in agenda.entries}
    assert by_id["two"].priority > by_id["hash"].priority
    assert by_id["two"].reason == "weak_area"
    assert by_id["hash"].reason == "revision_due"


def test_agenda_deterministic_for_seed():
    graph = _graph(*[_node(f"n{i}", f"Topic {i}") for i in range(6)])
    left = build_agenda(
        graph,
        duration_minutes=60,
        weak_concept_keys=[],
        project_defense=False,
        revision_due_keys=[],
        persona_id=None,
        seed="same",
    )
    right = build_agenda(
        graph,
        duration_minutes=60,
        weak_concept_keys=[],
        project_defense=False,
        revision_due_keys=[],
        persona_id=None,
        seed="same",
    )
    assert [entry.concept_id for entry in left.entries] == [
        entry.concept_id for entry in right.entries
    ]


def test_opening_not_hardest():
    graph = _graph(*_nodes())
    agenda = build_agenda(
        graph,
        duration_minutes=60,
        weak_concept_keys=[],
        project_defense=False,
        revision_due_keys=[],
        persona_id=None,
        seed="open",
    )
    assert agenda.opening_concept_id != "heap"


def test_wrap_blocked_when_bar_uncovered_and_time_left():
    graph = _graph(*_nodes()[:6])
    move, target, reason = guard_move(
        "wrap",
        None,
        graph=graph,
        states={},
        time_left_ratio=0.5,
        consecutive_same=0,
        current_id="arrays",
    )
    assert move == "switch"
    assert reason == "wrap_blocked_bar_uncovered"
    assert target == "heap"


def test_wrap_allowed_below_20_percent():
    graph = _graph(*_nodes())
    move, target, reason = guard_move(
        "wrap",
        None,
        graph=graph,
        states={},
        time_left_ratio=0.1,
        consecutive_same=0,
        current_id="arrays",
    )
    assert (move, target, reason) == ("wrap", None, None)


def test_max_consecutive_forces_neighbour():
    nodes = _nodes()
    graph = _graph(
        *nodes,
        edges=[ConceptEdge(source="arrays", target="two", relation="prerequisite")],
    )
    move, target, reason = guard_move(
        "deepen",
        "arrays",
        graph=graph,
        states={"arrays": ConceptConfidence(concept_id="arrays", attempts=3)},
        time_left_ratio=0.8,
        consecutive_same=3,
        current_id="arrays",
    )
    assert move == "neighbour"
    assert target == "two"
    assert reason == "max_consecutive"


def test_nudges_when_time_low():
    graph = _graph(_node("arrays", "Arrays"), flat=True)
    lines = nudges(graph, {}, 0.2)
    assert lines == ["must cover before wrap-up: Arrays"]
    assert nudges(graph, {}, 0.5) == []
