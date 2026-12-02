"""One healer pass. Each job skips itself when another worker holds its lock."""

from datetime import UTC, datetime, timedelta

from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.sqlalchemy import SessionFactory
from app.flags import Flag, is_enabled
from app.models.feedback import FeedbackReport
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import Track
from app.resilience.incidents import record, resolve_matching

log = get_logger(__name__)

_BRIEF_AGE = timedelta(minutes=5)
_REPORT_AGE = timedelta(minutes=2)
_EVAL_AGE = timedelta(minutes=5)


class HealReport(BaseModel):
    briefs_retried: int = 0
    reports_retried: int = 0
    evals_retried: int = 0
    vectors_reindexed: int = 0
    skipped_locked: int = 0


async def _try_lock(db: AsyncSession, name: str) -> bool:
    locked = (
        await db.execute(text("SELECT pg_try_advisory_lock(hashtext(:name))"), {"name": name})
    ).scalar()
    return bool(locked)


async def _unlock(db: AsyncSession, name: str) -> None:
    await db.execute(text("SELECT pg_advisory_unlock(hashtext(:name))"), {"name": name})


def _coverage(answer: str) -> str:
    text_answer = (answer or "").strip()
    if len(text_answer) >= int(get_settings().eval_min_answer_chars):
        return "partial"
    return "none"


async def _key_source(user_id) -> str:
    """Whose key a background call for this user would use now: ``user``, ``admin`` or
    ``none`` (so an exhausted-heal incident says whether it is the user's problem)."""
    from app.llm_access import LlmNotConfigured, resolve_chain

    try:
        return (await resolve_chain(user_id, purpose="background"))[0].source
    except LlmNotConfigured:
        return "none"
    except Exception:  # noqa: BLE001 — a diagnostic only
        return "unknown"


async def _heal_briefs(db: AsyncSession, now: datetime, report: HealReport) -> None:
    name = "heal:brief"
    if not await _try_lock(db, name):
        report.skipped_locked += 1
        return
    try:
        cap = int(get_settings().healer_max_attempts)
        cutoff = now - _BRIEF_AGE
        tracks = (
            (
                await db.execute(
                    select(Track)
                    .where(
                        Track.brief_status == "authoring",
                        Track.archived_at.is_(None),
                        Track.created_at <= cutoff,
                        Track.heal_attempts < cap,
                    )
                    .order_by(Track.created_at)
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        from app.services.events import publish_track_authoring_job

        for track in tracks:
            track.heal_attempts = int(track.heal_attempts or 0) + 1
            if track.heal_attempts >= cap:
                track.brief_status = "failed"
                await record(
                    "BRIEF_AUTHORING",
                    "track_creator",
                    "exhausted",
                    entity={"track_id": str(track.id)},
                    error=RuntimeError(
                        f"heal_attempts_exhausted key_source={await _key_source(track.user_id)}"
                    ),
                    exhausted=True,
                )
                continue
            await publish_track_authoring_job(track.id, track.user_id)
            report.briefs_retried += 1
        if tracks:
            await db.commit()
        if report.briefs_retried:
            await resolve_matching("BRIEF_AUTHORING", "track_creator")
    finally:
        await _unlock(db, name)


async def _heal_reports(db: AsyncSession, now: datetime, report: HealReport) -> None:
    name = "heal:report"
    if not await _try_lock(db, name):
        report.skipped_locked += 1
        return
    try:
        cap = int(get_settings().healer_max_attempts)
        cutoff = now - _REPORT_AGE
        sessions = (
            (
                await db.execute(
                    select(InterviewSession)
                    .outerjoin(FeedbackReport, FeedbackReport.session_id == InterviewSession.id)
                    .where(InterviewSession.status == "completed")
                    .where(InterviewSession.completed_at.is_not(None))
                    .where(InterviewSession.completed_at <= cutoff)
                    .where(FeedbackReport.id.is_(None))
                    .where(InterviewSession.heal_attempts < cap)
                    .order_by(InterviewSession.completed_at)
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        from app.services.events import publish_feedback_job

        for session in sessions:
            session.heal_attempts = int(session.heal_attempts or 0) + 1
            if session.heal_attempts >= cap:
                await record(
                    "FEEDBACK_REPORT",
                    "feedback",
                    "exhausted",
                    entity={"session_id": str(session.id)},
                    error=RuntimeError(
                        f"heal_attempts_exhausted key_source={await _key_source(session.user_id)}"
                    ),
                    exhausted=True,
                )
                continue
            await publish_feedback_job(session.id, session.track_id, session.user_id)
            report.reports_retried += 1
        if sessions:
            await db.commit()
        if report.reports_retried:
            await resolve_matching("FEEDBACK_REPORT", "feedback")
    finally:
        await _unlock(db, name)


async def _heal_evals(db: AsyncSession, now: datetime, report: HealReport) -> None:
    name = "heal:eval"
    if not await _try_lock(db, name):
        report.skipped_locked += 1
        return
    try:
        cutoff = now - _EVAL_AGE
        turns = (
            (
                await db.execute(
                    select(SessionTurn)
                    .where(SessionTurn.answer.is_not(None))
                    .where(SessionTurn.evaluation_coverage.is_(None))
                    .where(SessionTurn.answered_at.is_not(None))
                    .where(SessionTurn.answered_at <= cutoff)
                    .order_by(SessionTurn.answered_at)
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
        for turn in turns:
            turn.evaluation_coverage = _coverage(turn.answer or "")
            turn.evaluation_strengths = []
            turn.evaluation_gaps = []
            turn.evaluation_detail = {"notes_for_report": "deterministic_fallback"}
            turn.interviewer_notes = "deterministic_fallback"
            report.evals_retried += 1
        if turns:
            await db.commit()
        if report.evals_retried:
            await resolve_matching("INTERVIEW_TURN", "interview")
    finally:
        await _unlock(db, name)


async def _heal_vectors(db: AsyncSession, report: HealReport) -> None:
    name = "heal:vectors"
    if not await _try_lock(db, name):
        report.skipped_locked += 1
        return
    try:
        if not is_enabled(Flag.QDRANT_RETRIEVAL):
            return
        from app.retrieval import ensure_collections

        await ensure_collections()
        report.vectors_reindexed = 1
    finally:
        await _unlock(db, name)


async def _heal_reindex(db: AsyncSession, report: HealReport) -> None:
    """Advance (or resume after a restart) the embedding reindex by one bounded step."""
    name = "heal:reindex"
    if not await _try_lock(db, name):
        report.skipped_locked += 1
        return
    try:
        from app.retrieval import run_reindex_step

        await run_reindex_step()
    finally:
        await _unlock(db, name)


async def heal_once(now: datetime | None = None) -> HealReport:
    """Retry stuck briefs, reports, and unevaluated answers. Never raises."""
    moment = now or datetime.now(UTC)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    report = HealReport()
    try:
        async with SessionFactory() as db:
            await _heal_briefs(db, moment, report)
            await _heal_reports(db, moment, report)
            await _heal_evals(db, moment, report)
            await _heal_vectors(db, report)
            await _heal_reindex(db, report)
            from app.interview.concept_graph import BACKFILL_PER_TICK, enqueue_backfill

            await enqueue_backfill(db, batch=BACKFILL_PER_TICK)
            try:
                from app.db.mongo import get_mongo_db
                from app.privacy import heal_pending_deletions

                await heal_pending_deletions(db, get_mongo_db())
            except Exception as exc:
                log.warning(
                    "healer_deletions_failed",
                    module="resilience.healer",
                    error=type(exc).__name__,
                )
    except Exception as exc:
        log.warning("healer_pass_failed", module="resilience.healer", error=type(exc).__name__)
    log.info(
        "healer_pass",
        module="resilience.healer",
        briefs=report.briefs_retried,
        reports=report.reports_retried,
        evals=report.evals_retried,
        skipped=report.skipped_locked,
    )
    return report
