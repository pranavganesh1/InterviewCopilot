"""Resume background jobs that stopped at ``needs_key`` once the owner can use a model."""

from uuid import UUID

import structlog
from sqlalchemy import select

from app.db.sqlalchemy import SessionFactory
from app.models.feedback import FeedbackReport
from app.models.track import Track

from ._load import resolve_chain
from .contracts import LlmNotConfigured

log = structlog.get_logger(module="llm_access")


async def requeue_needs_key(user_id: UUID) -> int:
    """Re-queue the user's jobs that stopped at ``needs_key``; return how many were queued.

    Does nothing (returns 0) while the user still has no usable model, so saving a key
    that cannot serve their order does not bounce jobs straight back to ``needs_key``.
    Tracks go back to ``authoring`` (brief) or ``queued`` (concept graph), feedback
    reports to ``pending``. Jobs are published after the status change is committed.
    """
    try:
        await resolve_chain(user_id, purpose="background")
    except LlmNotConfigured:
        return 0

    from app.services.events import (
        publish_feedback_job,
        publish_graph_backfill,
        publish_track_authoring_job,
    )

    briefs: list[Track] = []
    graphs: list[Track] = []
    reports: list[FeedbackReport] = []
    async with SessionFactory() as db:
        tracks = (
            (
                await db.execute(
                    select(Track).where(
                        Track.user_id == user_id,
                        Track.archived_at.is_(None),
                        (Track.brief_status == "needs_key") | (Track.graph_status == "needs_key"),
                    )
                )
            )
            .scalars()
            .all()
        )
        for track in tracks:
            if track.brief_status == "needs_key":
                track.brief_status = "authoring"
                track.heal_attempts = 0
                briefs.append(track)
            elif track.graph_status == "needs_key":
                track.graph_status = "queued"
                track.heal_attempts = 0
                graphs.append(track)
        reports = list(
            (
                await db.execute(
                    select(FeedbackReport).where(
                        FeedbackReport.user_id == user_id, FeedbackReport.status == "needs_key"
                    )
                )
            )
            .scalars()
            .all()
        )
        for report in reports:
            report.status = "pending"
        await db.commit()

        for track in briefs:
            await publish_track_authoring_job(track.id, user_id)
        for track in graphs:
            await publish_graph_backfill(track.id)
        for report in reports:
            await publish_feedback_job(report.session_id, report.track_id, user_id)

    queued = len(briefs) + len(graphs) + len(reports)
    if queued:
        log.info("needs_key_requeued", briefs=len(briefs), graphs=len(graphs), reports=len(reports))
    return queued
