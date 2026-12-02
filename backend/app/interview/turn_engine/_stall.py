"""A question when the model is down or the guard changes the target."""

from app.agents.question_dedupe import is_duplicate_question
from app.agents.session_pool import areas_soft_match
from app.interview.concept_graph.contracts import ConceptGraph


def _already_asked(candidate: str, asked: list[str], seen: set[str]) -> bool:
    norm = candidate.strip().lower()
    return norm in seen or is_duplicate_question(candidate, asked)


def seed_question(graph: ConceptGraph, node_id: str, asked: list[str]) -> str | None:
    by_id = {node.id: node for node in graph.nodes}
    node = by_id.get(node_id)
    if node is None:
        return None
    seen = {item.strip().lower() for item in asked}
    for seed in node.seed_questions:
        if not _already_asked(seed, asked, seen):
            return seed
    for probe in node.probes:
        text = probe if probe.endswith("?") else f"Can you walk through {probe}?"
        if not _already_asked(text, asked, seen):
            return text
    for raw in getattr(graph, "question_bank", []) or []:
        if isinstance(raw, dict) and areas_soft_match(node.area, str(raw.get("area") or "")):
            question = str(raw.get("question") or "")
            if question and not _already_asked(question, asked, seen):
                return question
    for fallback in (
        f"Walk through one concrete example of {node.name}.",
        f"Describe a practical scenario or trade-off involving {node.name}.",
        f"Explain how {node.name} behaves on an edge case.",
    ):
        if not _already_asked(fallback, asked, seen):
            return fallback
    return f"Walk through one concrete example of {node.name}."
