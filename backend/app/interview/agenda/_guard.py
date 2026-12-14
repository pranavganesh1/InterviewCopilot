"""Wrap and consecutive-turn guards. Below 20% time, wrap is allowed."""

from typing import Literal

from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.concept_graph.core import neighbours
from app.interview.confidence.contracts import ConceptConfidence


def uncovered_bar(graph: ConceptGraph, states: dict[str, ConceptConfidence]) -> list[ConceptNode]:
    found = []
    for node in graph.nodes:
        if node.origin == "dynamic" or node.bar_depth < 1:
            continue
        state = states.get(node.id)
        if state is None or state.attempts == 0:
            found.append(node)
    return found


def _priority(node: ConceptNode) -> float:
    return node.bar_depth * node.weight


def _pick_next_concept(
    graph: ConceptGraph,
    states: dict[str, ConceptConfidence],
    uncovered: list[ConceptNode],
    current_id: str | None,
) -> str | None:
    visited = {node_id for node_id, state in states.items() if state.attempts}
    options = [node for node, _relation in neighbours(graph, current_id)] if current_id else []
    fresh = [node for node in options if node.id not in visited]
    pool = fresh or options
    if pool:
        pool.sort(key=lambda node: (node.id in visited, -_priority(node)))
        return pool[0].id
    pending = [node for node in uncovered if node.id != current_id]
    if pending:
        return max(pending, key=_priority).id
    return None


def guard_move(
    move: str,
    target_id: str | None,
    *,
    graph: ConceptGraph,
    states: dict[str, ConceptConfidence],
    time_left_ratio: float,
    consecutive_same: int,
    current_id: str | None,
    max_consecutive: int = 3,
    mode: Literal["strict", "guided"] = "strict",
    last_depth: int | None = None,
    last_vague: bool = False,
    coach_count: int = 0,
    max_coach: int = 2,
    session_coach_count: int = 0,
    session_coach_budget: int | None = None,
) -> tuple[str, str | None, str | None]:
    if mode == "strict" and move == "coach":
        return "deepen", target_id or current_id, "coach_not_in_strict"
    session_open = session_coach_budget is None or session_coach_count < session_coach_budget
    answered_weakly = (last_depth is not None and last_depth <= 1) or last_vague
    if mode == "guided" and answered_weakly and coach_count < max_coach and session_open:
        return "coach", current_id, "guided_coach"
    uncovered = uncovered_bar(graph, states)
    if mode == "guided" and move == "coach" and (coach_count >= max_coach or not session_open):
        picked = _pick_next_concept(graph, states, uncovered, current_id)
        return "neighbour", picked or target_id, "max_coach"
    if move == "wrap" and uncovered and time_left_ratio >= 0.2:
        pick = max(uncovered, key=_priority)
        return "switch", pick.id, "wrap_blocked_bar_uncovered"
    same = target_id in {None, current_id}
    if consecutive_same >= max_consecutive and move in {"deepen", "revisit"} and same:
        picked = _pick_next_concept(graph, states, uncovered, current_id)
        return "neighbour", picked or target_id, "max_consecutive"
    return move, target_id, None


def nudges(
    graph: ConceptGraph, states: dict[str, ConceptConfidence], time_left_ratio: float
) -> list[str]:
    uncovered = uncovered_bar(graph, states)
    if time_left_ratio < 0.35 and uncovered:
        names = ", ".join(node.name for node in uncovered)
        return [f"must cover before wrap-up: {names}"]
    return []
