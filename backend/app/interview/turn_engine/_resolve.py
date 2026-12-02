"""Resolve a model-proposed concept to an existing node when it is the same idea."""

from app.interview.concept_graph.contracts import ConceptGraph, ConceptNode
from app.interview.concept_graph.core import concept_key, resolve_or_add
from app.llm_access import Owner
from app.retrieval.contracts import VectorDoc


async def resolve_target(
    graph: ConceptGraph, target: str, track_id: str, *, user_id: Owner
) -> tuple[ConceptGraph, ConceptNode, bool]:
    by_id = {node.id: node for node in graph.nodes}
    if target in by_id:
        return graph, by_id[target], False
    updated, node, added = resolve_or_add(graph, target)
    if not added:
        return updated, node, False
    from app.retrieval import search, upsert

    hits = await search(
        "concepts", target, filters={"track_id": str(track_id)}, limit=1, user_id=user_id
    )
    if hits and hits[0].score >= 0.85:
        found = by_id.get(str(hits[0].payload.get("node_id")))
        if found is not None:
            return graph, found, False
    await upsert(
        [
            VectorDoc(
                id=f"{track_id}:{node.id}",
                collection="concepts",
                text=node.name,
                payload={
                    "track_id": str(track_id),
                    "node_id": node.id,
                    "key": concept_key(node.name),
                    "area": node.area,
                    "bar_depth": 0,
                },
            )
        ],
        user_id=user_id,
    )
    return updated, node, True
