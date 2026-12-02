"""Code-only verdict against the company bar. No model call."""

from datetime import UTC, datetime

from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.confidence.contracts import ConceptConfidence
from app.interview.hire_signal.contracts import BarResult, HireSignal, HireThresholds

_POINTS = {"met": 1.0, "partial": 0.5, "not_met": 0.0}


def _status(node: ConceptNode, state: ConceptConfidence | None, thresholds: HireThresholds) -> str:
    if state is None or state.attempts == 0:
        return "not_assessed"
    if (
        state.depth_estimate >= node.bar_depth - thresholds.met_slack
        and state.confidence >= thresholds.min_confidence
    ):
        return "met"
    if state.depth_estimate >= node.bar_depth - thresholds.partial_slack:
        return "partial"
    return "not_met"


def _row(node: ConceptNode, state: ConceptConfidence | None, status: str) -> BarResult:
    return BarResult(
        concept_id=node.id,
        name=node.name,
        bar_depth=node.bar_depth,
        depth_estimate=0.0 if state is None else state.depth_estimate,
        confidence=0.0 if state is None else state.confidence,
        status=status,  # type: ignore[arg-type]
        weight=node.weight,
    )


def _verdict(
    graph: ConceptGraph,
    required: list[BarResult],
    score: float,
    coverage: float,
    thresholds: HireThresholds,
) -> str:
    if graph.is_flat or coverage < thresholds.min_bar_coverage:
        return "insufficient_evidence"
    critical_miss = any(
        row.status == "not_met" and row.weight >= thresholds.critical_weight for row in required
    )
    if score >= thresholds.strong_hire and not critical_miss:
        return "strong_hire"
    if score >= thresholds.hire:
        return "hire"
    if score >= thresholds.lean_no:
        return "lean_no"
    return "no_hire"


def compute(
    graph: ConceptGraph,
    states: dict[str, ConceptConfidence],
    thresholds: HireThresholds | None = None,
) -> HireSignal:
    chosen = thresholds or HireThresholds()
    required: list[BarResult] = []
    beyond: list[BarResult] = []
    for node in graph.nodes:
        state = states.get(node.id)
        status = _status(node, state, chosen)
        row = _row(node, state, status)
        if node.origin == "dynamic" or node.bar_depth == 0:
            beyond.append(row)
        elif node.bar_depth >= 1 and node.origin in {"authored", "flat"}:
            required.append(row)
    assessed = [row for row in required if row.status != "not_assessed"]
    required_weight = sum(row.weight for row in required)
    assessed_weight = sum(row.weight for row in assessed)
    coverage = (assessed_weight / required_weight) if required_weight else 0.0
    score = (
        sum(row.weight * _POINTS[row.status] for row in assessed) / assessed_weight
        if assessed_weight
        else 0.0
    )
    return HireSignal(
        verdict=_verdict(graph, required, score, coverage, chosen),  # type: ignore[arg-type]
        score=score,
        bar_coverage=coverage,
        per_concept=required,
        beyond_bar=beyond,
        graph_is_flat=graph.is_flat,
        thresholds=chosen.model_dump(),
        computed_at=datetime.now(UTC),
    )
