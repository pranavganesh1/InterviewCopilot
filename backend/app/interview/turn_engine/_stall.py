"""A question when the model is down or the guard changes the target."""

from app.agents.session_pool import areas_soft_match
from app.interview.concept_graph.contracts import ConceptGraph


def seed_question(graph: ConceptGraph, node_id: str, asked: list[str]) -> str | None:
    by_id = {node.id: node for node in graph.nodes}
    node = by_id.get(node_id)
    if node is None:
        return None
    seen = {item.strip().lower() for item in asked}
    for seed in node.seed_questions:
        if seed.strip().lower() not in seen:
            return seed
    for probe in node.probes:
        text = probe if probe.endswith("?") else f"Can you walk through {probe}?"
        if text.strip().lower() not in seen:
            return text
    for raw in getattr(graph, "question_bank", []) or []:
        if isinstance(raw, dict) and areas_soft_match(node.area, str(raw.get("area") or "")):
            question = str(raw.get("question") or "")
            if question and question.strip().lower() not in seen:
                return question
    return f"Walk through one concrete example of {node.name}."
