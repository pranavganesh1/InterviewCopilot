"""Author concept graphs for tracks created before graphs existed."""

import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.interview.concept_graph._author import author_concept_graph
from app.interview.concept_graph._repo import save_graph
from app.llm_access import LlmNotConfigured
from app.models.track import InterviewBrief, Track

log = get_logger(__name__)

BACKFILL_PER_TICK = 5
BACKFILL_SPACING_S = 20
_MAX_HEALS = 3


async def enqueue_backfill(db: AsyncSession, *, batch: int = 20) -> int:
    rows = (
        (
            await db.execute(
                select(Track)
                .where(
                    Track.graph_status == "none",
                    Track.archived_at.is_(None),
                    Track.brief_status == "ready",
                )
                .order_by(Track.created_at)
                .limit(batch)
            )
        )
        .scalars()
        .all()
    )
    from app.services.events import publish_graph_backfill

    queued = 0
    for track in rows:
        track.graph_status = "queued"
        await publish_graph_backfill(track.id)
        queued += 1
    if queued:
        await db.commit()
    return queued


async def backfill_one(
    db: AsyncSession, track_id: uuid.UUID
) -> Literal["done", "skipped", "failed", "needs_key"]:
    track = await db.get(Track, track_id)
    if track is None or track.archived_at is not None:
        return "skipped"
    if track.graph_status == "ready":
        return "skipped"
    brief = (
        await db.execute(
            select(InterviewBrief)
            .where(InterviewBrief.track_id == track.id)
            .order_by(InterviewBrief.version.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if brief is None:
        return "skipped"
    try:
        graph = await author_concept_graph(brief.content, track, None)
        content = dict(brief.content or {})
        content["concept_graph"] = graph.model_dump(mode="json", by_alias=True)
        brief.content = content
        await save_graph(db, track.id, brief.id, graph)
        track.graph_status = "ready"
        await db.commit()
        return "done"
    except LlmNotConfigured:
        # Not a failed attempt: nothing was tried, so no heal attempt is burned. The
        # track waits at ``needs_key`` until a key is saved (llm_access.requeue_needs_key).
        await db.rollback()
        track = await db.get(Track, track_id)
        if track is None:
            return "failed"
        track.graph_status = "needs_key"
        await db.commit()
        log.info("graph_backfill_needs_key", module="concept_graph", track_id=str(track_id))
        return "needs_key"
    except Exception as exc:  # noqa: BLE001 — status records the failure
        await db.rollback()
        track = await db.get(Track, track_id)
        if track is None:
            return "failed"
        track.heal_attempts = int(track.heal_attempts or 0) + 1
        track.graph_status = "failed" if track.heal_attempts >= _MAX_HEALS else "queued"
        await db.commit()
        log.warning("graph_backfill_failed", module="concept_graph", error=str(exc)[:160])
        return "failed"
