"""Resume background jobs that stopped at ``needs_key`` once the owner can use a model."""

from uuid import UUID

import structlog
from sqlalchemy import select, update

from app.db.sqlalchemy import SessionFactory
from app.models.feedback import FeedbackReport
from app.models.track import Track

from ._load import resolve_chain
from .contracts import LlmNotConfigured

log = structlog.get_logger(module="llm_access")


async def requeue_needs_key(user_id: UUID | None = None) -> int:
    """Resume stalled background work; return how many jobs were published.

    ``user_id`` resumes one user's jobs (after they saved a key, changed their order,
    were marked paid...). ``None`` resumes every owner who has stalled jobs and now
    resolves a model (after an admin key, admin order or switch change). Each owner
    goes through the same policy as a live call, so nobody is resumed while they still
    have no usable model.

    Rows are claimed with a conditional ``UPDATE ... RETURNING``, so concurrent calls
    publish each job once. A job whose publish fails goes back to ``needs_key`` and the
    next trigger resumes it.
    """
    if user_id is None:
        return await _requeue_everyone()
    try:
        await resolve_chain(user_id, purpose="background")
    except LlmNotConfigured:
        return 0
    return await _requeue_owner(user_id)


async def _requeue_everyone() -> int:
    async with SessionFactory() as db:
        track_owners = (
            (
                await db.execute(
                    select(Track.user_id)
                    .where(
                        Track.archived_at.is_(None),
                        (Track.brief_status == "needs_key") | (Track.graph_status == "needs_key"),
                    )
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
        report_owners = (
            (
                await db.execute(
                    select(FeedbackReport.user_id)
                    .where(FeedbackReport.status == "needs_key")
                    .distinct()
                )
            )
            .scalars()
            .all()
        )
    queued = 0
    for owner in {*track_owners, *report_owners}:
        queued += await requeue_needs_key(owner)
    return queued


async def _requeue_owner(user_id: UUID) -> int:
    from app.services.events import (
        publish_feedback_job,
        publish_graph_backfill,
        publish_track_authoring_job,
    )

    async with SessionFactory() as db:
        briefs = (
            (
                await db.execute(
                    update(Track)
                    .where(
                        Track.user_id == user_id,
                        Track.archived_at.is_(None),
                        Track.brief_status == "needs_key",
                    )
                    .values(brief_status="authoring", heal_attempts=0)
                    .returning(Track.id)
                )
            )
            .scalars()
            .all()
        )
        graphs = (
            (
                await db.execute(
                    update(Track)
                    .where(
                        Track.user_id == user_id,
                        Track.archived_at.is_(None),
                        Track.graph_status == "needs_key",
                        Track.brief_status == "ready",
                    )
                    .values(graph_status="queued", heal_attempts=0)
                    .returning(Track.id)
                )
            )
            .scalars()
            .all()
        )
        reports = (
            await db.execute(
                update(FeedbackReport)
                .where(FeedbackReport.user_id == user_id, FeedbackReport.status == "needs_key")
                .values(status="pending")
                .returning(FeedbackReport.id, FeedbackReport.session_id, FeedbackReport.track_id)
            )
        ).all()
        await db.commit()

        queued = 0
        for track_id in briefs:
            if await publish_track_authoring_job(track_id, user_id):
                queued += 1
            else:
                await _unclaim(db, Track, track_id, "brief_status", "authoring")
        for track_id in graphs:
            if await publish_graph_backfill(track_id):
                queued += 1
            else:
                await _unclaim(db, Track, track_id, "graph_status", "queued")
        for report_id, session_id, track_id in reports:
            if await publish_feedback_job(session_id, track_id, user_id):
                queued += 1
            else:
                await _unclaim(db, FeedbackReport, report_id, "status", "pending")

    if queued:
        log.info("needs_key_requeued", briefs=len(briefs), graphs=len(graphs), reports=len(reports))
    return queued


async def _unclaim(db, model, row_id, column: str, claimed_as: str) -> None:
    """A publish failed: put the row back so the next trigger resumes it."""
    column_attr = getattr(model, column)
    await db.execute(
        update(model)
        .where(model.id == row_id, column_attr == claimed_as)
        .values({column: "needs_key"})
    )
    await db.commit()
    log.warning("needs_key_publish_failed", table=model.__tablename__, row=str(row_id))
