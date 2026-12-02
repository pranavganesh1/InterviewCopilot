"""A flat graph is one node per brief area and no edges."""

from app.agents.session_pool import areas_soft_match
from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.concept_graph.core._keys import concept_key


def flat_graph_from_brief(brief_content: dict) -> ConceptGraph:
    content = brief_content or {}
    areas = content.get("question_areas") or []
    bank = content.get("question_bank") or []
    nodes: list[ConceptNode] = []
    seen: set[str] = set()
    for raw in areas:
        if isinstance(raw, str):
            name = raw
        elif isinstance(raw, dict):
            name = str(raw.get("topic") or raw.get("name") or raw.get("area") or "")
        else:
            continue
        name = name.strip()
        if not name:
            continue
        key = concept_key(name)
        if key in seen:
            continue
        seen.add(key)
        seeds = []
        for entry in bank:
            if not isinstance(entry, dict):
                continue
            if not areas_soft_match(name, str(entry.get("area") or entry.get("topic") or "")):
                continue
            question = str(entry.get("question") or entry.get("text") or "").strip()
            if question:
                seeds.append(question)
            if len(seeds) >= 4:
                break
        nodes.append(
            ConceptNode(
                id=key.replace(" ", "-"),
                name=name,
                area=name,
                bar_depth=2,
                seed_questions=seeds,
                origin="flat",
            )
        )
    return ConceptGraph(nodes=nodes, edges=[], is_flat=True)
