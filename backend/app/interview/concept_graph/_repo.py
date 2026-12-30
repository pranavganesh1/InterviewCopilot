"""Persist concept graphs and mirror them into the vector index."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.interview.concept_graph.contracts import ConceptGraph
from app.interview.concept_graph.core import concept_key, flat_graph_from_brief
from app.models.concept import ConceptNodeRow
from app.models.track import InterviewBrief
from app.retrieval.contracts import VectorDoc


async def save_graph(
    db: AsyncSession, track_id: uuid.UUID, brief_id: uuid.UUID, graph: ConceptGraph
) -> None:
    await db.execute(delete(ConceptNodeRow).where(ConceptNodeRow.brief_id == brief_id))
    for node in graph.nodes:
        db.add(
            ConceptNodeRow(
                track_id=track_id,
                brief_id=brief_id,
                node_id=node.id[:64],
                key=concept_key(node.name)[:160],
                name=node.name[:255],
                area=node.area[:255],
                bar_depth=node.bar_depth,
                weight=node.weight,
                origin=node.origin,
            )
        )


async def load_graph(
    db: AsyncSession, track_id: uuid.UUID, brief_version: int | None = None
) -> ConceptGraph:
    stmt = select(InterviewBrief).where(InterviewBrief.track_id == track_id)
    if brief_version is not None:
        stmt = stmt.where(InterviewBrief.version == brief_version)
    else:
        stmt = stmt.order_by(InterviewBrief.version.desc())
    result = await db.execute(stmt.limit(1))
    brief = result.scalar_one_or_none()
    content = dict(brief.content) if brief is not None and isinstance(brief.content, dict) else {}
    raw = content.get("concept_graph")
    if isinstance(raw, dict) and raw.get("nodes"):
        try:
            return ConceptGraph.model_validate(raw)
        except ValueError:
            pass
    return flat_graph_from_brief(content)


async def index_graph_vectors(
    track_id: uuid.UUID, graph: ConceptGraph, *, user_id: uuid.UUID
) -> None:
    from app.retrieval import upsert

    docs = [
        VectorDoc(
            id=f"{track_id}:{node.id}",
            collection="concepts",
            text=f"{node.name}. {node.area}",
            payload={
                "track_id": str(track_id),
                "node_id": node.id,
                "key": concept_key(node.name),
                "area": node.area,
                "bar_depth": node.bar_depth,
            },
        )
        for node in graph.nodes
    ]
    if docs:
        await upsert(docs, user_id=user_id)
