"""Hire-signal verdicts against a company bar."""

from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence
from app.interview.hire_signal import compute


def _node(
    node_id: str, *, bar: int = 2, weight: float = 1.0, origin: str = "authored"
) -> ConceptNode:
    return ConceptNode(
        id=node_id,
        name=node_id,
        area=node_id,
        bar_depth=bar,
        weight=weight,
        origin=origin,  # type: ignore[arg-type]
    )


def _state(node_id: str, depth: float, confidence: float, attempts: int = 2) -> ConceptConfidence:
    return ConceptConfidence(
        concept_id=node_id,
        depth_estimate=depth,
        confidence=confidence,
        attempts=attempts,
        weight_sum=1,
    )


def _graph(nodes: list[ConceptNode], *, flat: bool = False) -> ConceptGraph:
    return ConceptGraph(nodes=nodes, edges=[], is_flat=flat)


def _core(count: int = 6) -> list[ConceptNode]:
    return [_node(f"c{index}") for index in range(count)]


def test_all_met_strong_hire():
    nodes = _core()
    states = {node.id: _state(node.id, 3, 0.9) for node in nodes}
    signal = compute(_graph(nodes), states)
    assert signal.verdict == "strong_hire"
    assert signal.score == 1
    assert signal.version == "hire_signal@1"


def test_critical_not_met_blocks_strong_hire():
    nodes = [*_core(20), _node("core", weight=2.0)]
    states = {node.id: _state(node.id, 3, 0.9) for node in nodes}
    states["core"] = _state("core", 0.2, 0.2)
    signal = compute(_graph(nodes), states)
    assert signal.score >= 0.85
    assert signal.verdict == "hire"


def test_beyond_bar_failure_does_not_lower_score():
    nodes = [*_core(), _node("sliding-window", bar=0, origin="authored")]
    states = {node.id: _state(node.id, 3, 0.9) for node in nodes if node.bar_depth >= 1}
    states["sliding-window"] = _state("sliding-window", 0.0, 0.1)
    signal = compute(_graph(nodes), states)
    assert signal.verdict == "strong_hire"
    assert signal.beyond_bar[0].concept_id == "sliding-window"
    assert signal.score == 1


def test_low_coverage_insufficient():
    nodes = _core()
    states = {nodes[0].id: _state(nodes[0].id, 3, 0.9)}
    signal = compute(_graph(nodes), states)
    assert signal.bar_coverage < 0.5
    assert signal.verdict == "insufficient_evidence"


def test_zero_touched_insufficient():
    signal = compute(_graph(_core()), {})
    assert signal.bar_coverage == 0
    assert signal.verdict == "insufficient_evidence"


def test_flat_graph_insufficient():
    nodes = [_node("arrays", origin="flat")]
    signal = compute(_graph(nodes, flat=True), {"arrays": _state("arrays", 3, 0.9)})
    assert signal.verdict == "insufficient_evidence"


def test_dynamic_nodes_beyond_bar():
    nodes = [*_core(), _node("bloom", bar=0, origin="dynamic")]
    states = {node.id: _state(node.id, 3, 0.9) for node in nodes}
    signal = compute(_graph(nodes), states)
    assert [row.concept_id for row in signal.beyond_bar] == ["bloom"]
    assert signal.score == 1


def test_partial_scoring_half():
    nodes = _core()
    states = {node.id: _state(node.id, 1.2, 0.2) for node in nodes}
    signal = compute(_graph(nodes), states)
    assert all(row.status == "partial" for row in signal.per_concept)
    assert signal.score == 0.5


def test_low_confidence_not_met_even_if_depth_high():
    nodes = _core()
    states = {node.id: _state(node.id, 3.0, 0.1) for node in nodes}
    signal = compute(_graph(nodes), states)
    assert all(row.status != "met" for row in signal.per_concept)
    assert signal.verdict != "strong_hire"
