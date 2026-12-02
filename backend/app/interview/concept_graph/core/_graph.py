"""Neighbour lookup and dynamic-node resolution. No I/O."""

from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.concept_graph.core._keys import concept_key


def neighbours(graph: ConceptGraph, node_id: str) -> list[tuple[ConceptNode, str]]:
    by_id = {node.id: node for node in graph.nodes}
    found: list[tuple[ConceptNode, str]] = []
    for edge in graph.edges:
        if edge.source == node_id and edge.target in by_id:
            found.append((by_id[edge.target], edge.relation))
        elif edge.target == node_id and edge.source in by_id:
            relation = "builds_on" if edge.relation == "prerequisite" else edge.relation
            found.append((by_id[edge.source], relation))
    return found


def resolve_or_add(
    graph: ConceptGraph, name: str, *, area: str | None = None
) -> tuple[ConceptGraph, ConceptNode, bool]:
    key = concept_key(name)
    for node in graph.nodes:
        if node.id == name or concept_key(node.name) == key or concept_key(node.id) == key:
            return graph, node, False
    node = ConceptNode(
        id=key.replace(" ", "-") or "dynamic",
        name=name.strip() or "Dynamic concept",
        area=area or "General",
        bar_depth=0,
        weight=1.0,
        origin="dynamic",
    )
    updated = graph.model_copy(update={"nodes": [*graph.nodes, node]})
    return updated, node, True
