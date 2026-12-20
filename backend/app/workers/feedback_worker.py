"""Feedback worker: consumes feedback.jobs from NATS JetStream.

Run: cd backend && uv run python -m app.workers.feedback_worker
Catch-up mode (no NATS): uv run python -m app.workers.feedback_worker --catch-up
"""

import asyncio
import json
import os
import signal
import sys
import time
import uuid
from contextlib import suppress
from datetime import UTC, datetime, timedelta

from nats.js.api import ConsumerConfig, DeliverPolicy, StreamConfig
from sqlalchemy import Float, and_, or_, select, text

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.db.sqlalchemy import SessionFactory
from app.models.feedback import FeedbackReport
from app.models.interview import InterviewSession
from app.models.track import Track
from app.services import events
from app.services.feedback_service import process_session_feedback

log = get_logger(__name__)

_SESSION_NOT_FOUND_MAX_DELIVERIES = 3
_SESSION_NOT_FOUND_NAK_DELAY_S = 5
# Fixed key so concurrent worker processes serialize catch-up passes.
_CATCH_UP_ADVISORY_LOCK_KEY = 0x1C_FEED_BAC1
_CATCH_UP_MAX_FAILURES = 3
# In-memory fail counts for this process only (session_id -> count).
_catch_up_failures: dict[str, int] = {}


class PermanentFeedbackError(Exception):
    """Job cannot succeed on retry (e.g. session permanently missing)."""


class RetryableFeedbackError(Exception):
    """Transient failure — nak and redeliver shortly."""

    def __init__(self, message: str, *, delay: int = _SESSION_NOT_FOUND_NAK_DELAY_S):
        super().__init__(message)
        self.delay = delay


def _worker_database_name() -> str:
    return get_settings().database_url.rsplit("/", 1)[-1]


def reset_catch_up_failures() -> None:
    """Test helper: clear the in-process failure memory."""
    _catch_up_failures.clear()


def _is_foreign_database(event: dict) -> bool:
    """Jobs published by another environment (e.g. pytest) must not touch this database."""
    publisher_db = event.get("database")
    return bool(publisher_db) and publisher_db != _worker_database_name()


async def process_event(data: bytes, *, num_delivered: int = 1) -> dict:
    event = json.loads(data)
    session_id = event.get("session_id")
    job_id = event.get("job_id")
    publisher_db = event.get("database")
    if not session_id:
        raise PermanentFeedbackError("feedback job missing session_id")

    worker_db = _worker_database_name()
    log.info(
        "feedback_job_received",
        session_id=str(session_id),
        job_id=job_id,
        publisher_database=publisher_db,
        worker_database=worker_db,
    )

    # Jobs published by another environment (e.g. pytest → interviewcopilot_test)
    # must not be processed against this worker's database.
    if publisher_db and publisher_db != worker_db:
        log.warning(
            "feedback_job_foreign_database",
            session_id=str(session_id),
            job_id=job_id,
            publisher_database=publisher_db,
            worker_database=worker_db,
        )
        return {"skipped": True, "reason": "foreign_database"}

    async with SessionFactory() as db:
        # Confirm which DB this connection actually hit.
        try:
            live_db = (await db.execute(text("SELECT current_database()"))).scalar()
        except Exception:
            live_db = worker_db
        log.info(
            "feedback_job_db_check",
            session_id=str(session_id),
            job_id=job_id,
            current_database=live_db,
        )
        try:
            result = await process_session_feedback(db, session_id)
        except LookupError as exc:
            if str(exc) == "session_not_found":
                detail = (
                    f"session_not_found session_id={session_id} job_id={job_id} "
                    f"worker_database={live_db} publisher_database={publisher_db}"
                )
                if num_delivered <= _SESSION_NOT_FOUND_MAX_DELIVERIES:
                    raise RetryableFeedbackError(detail) from exc
                raise PermanentFeedbackError(detail) from exc
            raise
        except (ValueError, TypeError) as exc:
            raise PermanentFeedbackError(
                f"invalid_session_id session_id={session_id} job_id={job_id} error={exc}"
            ) from exc
        log.info(
            "feedback_processed",
            session_id=str(session_id),
            job_id=job_id,
            outcome=result.get("skipped", "processed") if isinstance(result, dict) else "processed",
        )
        from app.notifications import Notification, notify

        sess = await db.get(InterviewSession, uuid.UUID(str(session_id)))
        needs_key = isinstance(result, dict) and result.get("needs_key")
        duplicate = isinstance(result, dict) and (result.get("replayed") or result.get("skipped"))
        if sess is not None and not needs_key and not duplicate:
            await notify(
                Notification(
                    user_id=str(sess.user_id),
                    kind="report_ready",
                    data={"session_id": str(session_id)},
                )
            )
        return result if isinstance(result, dict) else {"ok": True}


async def author_pending_tracks(db, limit: int = 50) -> int:
    """Author briefs for tracks still in brief_status "authoring" (M11)."""
    from app.services.track_service import author_brief_for_track

    pending = (
        (
            await db.execute(
                select(Track)
                .where(
                    Track.brief_status == "authoring",
                    Track.archived_at.is_(None),
                )
                .order_by(Track.created_at)
                .limit(limit)
            )
        )
        .scalars()
        .all()
    )
    if not pending:
        return 0
    done = 0
    for t in pending:
        try:
            await author_brief_for_track(db, t.id)
            done += 1
        except Exception as exc:
            log.error("track_authoring_failed", track_id=str(t.id), error=str(exc)[:160])
    return done


async def catch_up_once(min_age_seconds: int = 0, limit: int = 20) -> int:
    """Process completed sessions that still lack a FeedbackReport.

    Only sessions whose completed_at is at least min_age_seconds old are
    considered. At most `limit` sessions are attempted per pass. Returns the
    number successfully processed. Uses a Postgres advisory lock so concurrent
    worker processes do not run catch-up at the same time.
    """
    processed = 0
    skipped = 0
    pending = 0

    async with SessionFactory() as db:
        locked = (
            await db.execute(
                text("SELECT pg_try_advisory_lock(:k)"),
                {"k": _CATCH_UP_ADVISORY_LOCK_KEY},
            )
        ).scalar()
        if not locked:
            log.info("catch_up_pass", pending=0, processed=0, skipped=0)
            return 0

        try:
            live_db = (await db.execute(text("SELECT current_database()"))).scalar()
            cutoff = datetime.now(UTC) - timedelta(seconds=max(0, min_age_seconds))
            sessions = (
                (
                    await db.execute(
                        select(InterviewSession)
                        .where(InterviewSession.status == "completed")
                        .where(InterviewSession.completed_at.is_not(None))
                        .where(InterviewSession.completed_at <= cutoff)
                        .outerjoin(FeedbackReport, FeedbackReport.session_id == InterviewSession.id)
                        .where(
                            or_(
                                FeedbackReport.id.is_(None),
                                and_(
                                    FeedbackReport.status == "pending",
                                    or_(
                                        FeedbackReport.content["_lease_until"].astext.is_(None),
                                        FeedbackReport.content["_lease_until"].astext.cast(Float)
                                        <= time.time(),
                                    ),
                                ),
                            )
                        )
                        .order_by(InterviewSession.completed_at.asc())
                    )
                )
                .scalars()
                .all()
            )
            pending = len(sessions)
            log.info("catch_up_scanning", pending=pending, database=live_db)

            attempted = 0
            for s in sessions:
                if attempted >= limit:
                    break
                sid = str(s.id)
                fails = _catch_up_failures.get(sid, 0)
                if fails >= _CATCH_UP_MAX_FAILURES:
                    skipped += 1
                    continue
                attempted += 1
                try:
                    await process_session_feedback(db, s.id)
                    log.info("catch_up_processed", session_id=sid)
                    _catch_up_failures.pop(sid, None)
                    processed += 1
                except Exception as exc:
                    _catch_up_failures[sid] = fails + 1
                    log.error("catch_up_failed", session_id=sid, error=str(exc))
                    if _catch_up_failures[sid] >= _CATCH_UP_MAX_FAILURES:
                        skipped += 1
                        log.error("catch_up_giving_up", session_id=sid)
        finally:
            await db.execute(
                text("SELECT pg_advisory_unlock(:k)"),
                {"k": _CATCH_UP_ADVISORY_LOCK_KEY},
            )

    log.info("catch_up_pass", pending=pending, processed=processed, skipped=skipped)
    return processed


async def run_catch_up() -> None:
    """CLI one-shot: process completed sessions missing reports AND author
    briefs for tracks still in "authoring" (M11 async track creation)."""
    async with SessionFactory() as db:
        await author_pending_tracks(db)
    await catch_up_once(min_age_seconds=0, limit=10_000)


async def _periodic_catch_up(interval_seconds: int) -> None:
    """Retired. The healer loop is the only periodic recovery pass."""
    from app.resilience.healer import heal_once

    while True:
        try:
            await heal_once()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.error("catch_up_loop_error", error=str(exc))
        await asyncio.sleep(interval_seconds)


def maybe_start_catch_up_task() -> asyncio.Task | None:
    """Periodic recovery lives on the healer role. This stays off."""
    return None


async def process_authoring_event(data: bytes) -> dict:
    """Process a track-authoring NATS job: author the brief for the track."""
    event = json.loads(data)
    track_id = event.get("track_id")
    if not track_id:
        raise PermanentFeedbackError("authoring job missing track_id")
    if _is_foreign_database(event):
        log.warning("authoring_job_foreign_database", track_id=str(track_id))
        return {"skipped": True, "reason": "foreign_database"}
    async with SessionFactory() as db:
        from app.services.track_service import author_brief_for_track

        try:
            result = await author_brief_for_track(db, uuid.UUID(track_id))
        except Exception as exc:
            log.error("authoring_job_failed", track_id=track_id, error=str(exc)[:200])
            raise
        if result is None:
            log.warning("authoring_job_track_gone", track_id=track_id)
        elif result.get("needs_key"):
            # Terminal until the owner saves a key; ack, do not notify or retry.
            log.info("authoring_job_needs_key", track_id=track_id)
        else:
            log.info("authoring_job_done", track_id=track_id)
            from app.notifications import Notification, notify

            uid = str(event.get("user_id") or "")
            if uid:
                await notify(
                    Notification(user_id=uid, kind="brief_ready", data={"track_id": str(track_id)})
                )
        return result or {"skipped": True}


async def process_graph_backfill_event(data: bytes) -> str:
    event = json.loads(data)
    track_id = event.get("track_id")
    if not track_id:
        raise PermanentFeedbackError("graph backfill missing track_id")
    if _is_foreign_database(event):
        log.warning("graph_backfill_foreign_database", track_id=str(track_id))
        return "skipped"
    async with SessionFactory() as db:
        from app.interview.concept_graph import backfill_one

        return await backfill_one(db, uuid.UUID(track_id))


async def run_graph_backfill_consumer(nc, stop: asyncio.Event | None = None) -> None:
    """Author concept graphs for tracks that predate the graph."""
    js = nc.jetstream()
    with suppress(Exception):
        await js.add_stream(
            StreamConfig(
                name=events.GRAPH_BACKFILL_STREAM,
                subjects=[events.GRAPH_BACKFILL_SUBJECT],
            )
        )
    sub = await js.pull_subscribe(events.GRAPH_BACKFILL_SUBJECT, durable="graph-backfill")
    log.info("graph_backfill_listening", subject=events.GRAPH_BACKFILL_SUBJECT)
    while stop is None or not stop.is_set():
        try:
            msgs = await sub.fetch(batch=1, timeout=5)
        except TimeoutError:
            continue
        except Exception as exc:
            log.warning("graph_backfill_fetch_error", error=str(exc))
            await asyncio.sleep(1)
            continue
        for msg in msgs:
            try:
                await process_graph_backfill_event(msg.data)
                await msg.ack()
            except Exception as exc:
                log.error("graph_backfill_error", error=str(exc)[:200])
                await msg.nak(delay=30)
            from app.interview.concept_graph import BACKFILL_SPACING_S

            await asyncio.sleep(BACKFILL_SPACING_S)


async def run_authoring_consumer(nc, stop: asyncio.Event | None = None) -> None:
    """Subscribe to track-authoring.jobs and process brief authoring requests."""
    js = nc.jetstream()
    with suppress(Exception):
        await js.add_stream(
            StreamConfig(name=events.AUTHORING_STREAM, subjects=[events.AUTHORING_SUBJECT])
        )
    with suppress(Exception):
        await js.add_consumer(
            events.AUTHORING_STREAM,
            config=ConsumerConfig(
                durable_name="authoring-worker",
                deliver_policy=DeliverPolicy.ALL,
                max_deliver=3,
                ack_wait=120,
            ),
        )
    sub = await js.pull_subscribe(events.AUTHORING_SUBJECT, durable="authoring-worker")
    log.info("authoring_worker_listening", subject=events.AUTHORING_SUBJECT)
    while stop is None or not stop.is_set():
        try:
            msgs = await sub.fetch(batch=1, timeout=5)
        except TimeoutError:
            continue
        except Exception as exc:
            log.warning("authoring_fetch_error", error=str(exc))
            await asyncio.sleep(1)
            continue
        for msg in msgs:
            heartbeat = asyncio.create_task(_keep_in_progress(msg))
            try:
                await process_authoring_event(msg.data)
                heartbeat.cancel()
                await msg.ack()
            except PermanentFeedbackError as exc:
                heartbeat.cancel()
                log.error("authoring_job_permanent_failure", error=str(exc))
                try:
                    await msg.term()
                except Exception:
                    await msg.ack()
            except Exception as exc:
                heartbeat.cancel()
                log.error("authoring_job_error", error=str(exc)[:200])
                await msg.nak(delay=30)


async def _keep_in_progress(msg, interval: float = 30.0) -> None:
    """Extend NATS ack_wait while a slow LLM brief job is still running."""
    while True:
        await asyncio.sleep(interval)
        with suppress(Exception):
            await msg.in_progress()


async def _run_feedback_consumer(nc, stop: asyncio.Event) -> None:
    settings = get_settings()
    js = nc.jetstream()
    with suppress(Exception):
        await js.add_stream(
            StreamConfig(name=events.FEEDBACK_STREAM, subjects=[events.FEEDBACK_SUBJECT])
        )
    # nats-py 2.x: the field is `durable_name` (NOT `durable`) — passing
    # `durable=` raises TypeError, which used to be silently suppressed and
    # then pull_subscribe auto-created the consumer with DEFAULT limits
    # (max_deliver=-1 → infinite redelivery on poison messages).
    with suppress(Exception):
        await js.add_consumer(
            events.FEEDBACK_STREAM,
            config=ConsumerConfig(
                durable_name="feedback-worker",
                deliver_policy=DeliverPolicy.ALL,
                max_deliver=5,
                ack_wait=300,
            ),
        )

    sub = await js.pull_subscribe(events.FEEDBACK_SUBJECT, durable="feedback-worker")
    log.info(
        "feedback_worker_listening", subject=events.FEEDBACK_SUBJECT, nats_url=settings.nats_url
    )
    while not stop.is_set():
        try:
            msgs = await sub.fetch(batch=1, timeout=5)
        except TimeoutError:
            continue
        except Exception as exc:
            log.warning("fetch_error", error=str(exc))
            await asyncio.sleep(1)
            continue
        for msg in msgs:
            num_delivered = 1
            with suppress(Exception):
                num_delivered = int(msg.metadata.num_delivered)
            try:
                await process_event(msg.data, num_delivered=num_delivered)
                await msg.ack()
            except RetryableFeedbackError as exc:
                log.warning(
                    "feedback_job_retryable",
                    error=str(exc),
                    num_delivered=num_delivered,
                    delay=exc.delay,
                )
                await msg.nak(delay=exc.delay)
            except PermanentFeedbackError as exc:
                # Poison / stale session IDs: terminate so they never redeliver.
                log.error("feedback_job_permanent_failure", error=str(exc))
                try:
                    await msg.term()
                except Exception:
                    await msg.ack()
            except Exception as exc:
                log.error(
                    "feedback_job_failed",
                    error=str(exc),
                    raw=msg.data.decode("utf-8", errors="replace")[:300],
                )
                await msg.nak(delay=10)


def _install_stop(stop: asyncio.Event) -> None:
    loop = asyncio.get_running_loop()

    def _request() -> None:
        log.info("worker_shutdown_requested")
        stop.set()

    try:
        loop.add_signal_handler(signal.SIGTERM, _request)
    except NotImplementedError:

        def _win_handler(*_args):
            loop.call_soon_threadsafe(_request)

        signal.signal(signal.SIGTERM, _win_handler)


async def run_worker() -> None:
    from app.llm.budget import bind_usage_db

    with bind_usage_db():
        await _run_worker()


async def _run_worker() -> None:
    from app.workers.loops import (
        drain_tasks,
        run_analytics_consumer,
        run_analytics_rollup,
        run_healer,
        start_worker_metrics,
    )
    from app.workers.roles import resolve_role, tasks_for_role

    settings = get_settings()
    role = resolve_role(os.environ.get("WORKER_ROLE"))
    names = tasks_for_role(role)
    log.info(
        "feedback_worker_db",
        database=settings.database_url.rsplit("/", 1)[-1],
        database_url_host=settings.database_url.split("@")[-1],
        nats_url=settings.nats_url,
        worker_role=role.value,
        tasks=names,
    )
    start_worker_metrics()
    stop = asyncio.Event()
    _install_stop(stop)
    # Connect before any "listening" log — fail fast if Docker/NATS is down.
    try:
        nc = await events.connect_nats(required=True)
    except Exception as exc:
        log.error(
            "feedback_worker_nats_connect_failed",
            nats_url=settings.nats_url,
            error=str(exc),
            hint=(
                "Start infra: cd infra && docker compose --env-file ../.env up -d"
                " postgres mongo nats litellm seaweedfs"
            ),
        )
        raise SystemExit(1) from exc

    tasks: list[asyncio.Task] = []
    if "feedback_consumer" in names:
        tasks.append(asyncio.create_task(_run_feedback_consumer(nc, stop)))
    if "feedback_catch_up" in names:
        catch_up_task = maybe_start_catch_up_task()
        if catch_up_task is not None:
            tasks.append(catch_up_task)
    if "authoring_consumer" in names:
        tasks.append(asyncio.create_task(run_authoring_consumer(nc, stop)))
    if "graph_backfill_consumer" in names:
        tasks.append(asyncio.create_task(run_graph_backfill_consumer(nc, stop)))
    if "healer" in names:
        tasks.append(asyncio.create_task(run_healer(stop)))
    if "analytics_consumer" in names:
        tasks.append(asyncio.create_task(run_analytics_consumer(nc, stop)))
    if "analytics_rollup" in names:
        tasks.append(asyncio.create_task(run_analytics_rollup(stop)))
    try:
        await stop.wait()
    finally:
        stop.set()
        await drain_tasks(tasks, nc, settings.worker_shutdown_grace_s)


def main() -> None:
    settings = get_settings()
    configure_logging(log_level=settings.log_level, json_logs=settings.app_env != "local")
    if "--catch-up" in sys.argv:
        asyncio.run(run_catch_up())
    else:
        with suppress(KeyboardInterrupt):
            asyncio.run(run_worker())


if __name__ == "__main__":
    main()
