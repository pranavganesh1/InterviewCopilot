"""Rank bar concepts into a short agenda. Ties shuffle from the session seed."""

import random

from app.agents.persona import get_persona
from app.agents.question_plan import target_subject_count
from app.interview.agenda.contracts import Agenda, AgendaEntry
from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.concept_graph.core import concept_key


def _tilt(node: ConceptNode, persona_id: str | None) -> float:
    persona = get_persona(persona_id)
    blob = f"{node.name} {node.area}".lower()
    if any(keyword in blob for keyword in persona.preferred_topic_keywords):
        return 0.4
    return 0.0


def _reason(node: ConceptNode, *, weak: bool, revision: bool, project: bool, tilt: float) -> str:
    if project and "project" in node.area.lower():
        return "project_defense"
    if weak:
        return "weak_area"
    if revision:
        return "revision_due"
    if tilt:
        return "persona"
    return "bar"


def _priority(node: ConceptNode, *, weak: bool, revision: bool, tilt: float) -> float:
    return node.bar_depth * node.weight + (1.5 if weak else 0.0) + (1.0 if revision else 0.0) + tilt


def build_agenda(
    graph: ConceptGraph,
    *,
    duration_minutes: int,
    weak_concept_keys: list[str],
    project_defense: bool,
    revision_due_keys: list[str],
    persona_id: str | None,
    seed: str,
    avoid_opening_areas: list[str] | None = None,
) -> Agenda:
    weak = {concept_key(key) for key in weak_concept_keys}
    due = {concept_key(key) for key in revision_due_keys}
    ranked: list[tuple[ConceptNode, float, str]] = []
    for node in graph.nodes:
        if node.origin == "dynamic" or node.bar_depth < 1:
            continue
        key = concept_key(node.name)
        is_weak = key in weak or node.id in weak_concept_keys
        is_due = key in due or node.id in revision_due_keys
        tilt = _tilt(node, persona_id)
        ranked.append(
            (
                node,
                _priority(node, weak=is_weak, revision=is_due, tilt=tilt),
                _reason(node, weak=is_weak, revision=is_due, project=project_defense, tilt=tilt),
            )
        )
    order = list(range(len(ranked)))
    random.Random(seed).shuffle(order)
    ranked = [
        ranked[index]
        for index in sorted(range(len(ranked)), key=lambda i: (-ranked[i][1], order[i]))
    ]
    count = target_subject_count(max(len(graph.nodes), 1), duration_minutes)
    chosen = ranked[: max(count, 1)] if ranked else []
    warm = [item for item in ranked if item[0].bar_depth <= 2] or ranked
    avoid_set = {concept_key(area) for area in (avoid_opening_areas or []) if area}
    if avoid_set:
        fresh = [
            item
            for item in warm
            if concept_key(item[0].area) not in avoid_set
            and concept_key(item[0].name) not in avoid_set
        ]
        if fresh:
            warm = fresh
    opening = warm[0][0].id if warm else (graph.nodes[0].id if graph.nodes else "")
    return Agenda(
        entries=[
            AgendaEntry(concept_id=node.id, reason=reason, priority=priority)  # type: ignore[arg-type]
            for node, priority, reason in chosen
        ],
        time_budget_min=duration_minutes,
        opening_concept_id=opening,
        created_from="flat" if graph.is_flat else "graph",
    )
