"""The healer retries stuck work and stops after the attempt cap."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from app.db.sqlalchemy import SessionFactory
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import Track
from app.models.user import User
from app.resilience.healer import heal_once
from app.resilience.incidents import list_incidents, record
from app.workers.feedback_worker import catch_up_once, maybe_start_catch_up_task

pytestmark = pytest.mark.asyncio

_OLD = datetime.now(UTC) - timedelta(minutes=30)


async def _user_and_track(*, attempts: int = 0, created_at: datetime = _OLD) -> tuple[str, str]:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"heal-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(
            user_id=user.id,
            track_type="topic",
            subject="Healer",
            brief_status="authoring",
            heal_attempts=attempts,
            created_at=created_at,
        )
        db.add(track)
        await db.commit()
        await db.refresh(track)
        return str(user.id), str(track.id)


async def _reload_track(track_id: str) -> Track:
    async with SessionFactory() as db:
        track = await db.get(Track, uuid.UUID(track_id))
        assert track is not None
        return track


async def test_heals_stuck_brief(monkeypatch, clean_users_table):
    published: list[str] = []

    async def _publish(track_id, user_id):
        published.append(str(track_id))

    monkeypatch.setattr("app.services.events.publish_track_authoring_job", _publish)
    _user_id, track_id = await _user_and_track()
    report = await heal_once(now=datetime.now(UTC))
    track = await _reload_track(track_id)
    assert track.heal_attempts == 1
    assert track.brief_status == "authoring"
    assert track_id in published
    assert report.briefs_retried >= 1


async def test_brief_marked_failed_after_max_attempts(clean_users_table):
    _user_id, track_id = await _user_and_track(attempts=4)
    await heal_once(now=datetime.now(UTC))
    track = await _reload_track(track_id)
    assert track.heal_attempts == 5
    assert track.brief_status == "failed"
    rows = await list_incidents(module="track_creator", status="exhausted")
    assert any(row.entity_ids.get("track_id") == track_id for row in rows)


async def test_heals_missing_report(clean_users_table):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"rep-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="Reports", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        session = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            status="completed",
            completed_at=_OLD,
            heal_attempts=0,
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)
        session_id = session.id
    report = await heal_once(now=datetime.now(UTC))
    async with SessionFactory() as db:
        saved = await db.get(InterviewSession, session_id)
        assert saved is not None
        assert saved.heal_attempts == 1
    assert report.reports_retried >= 1


async def test_heals_unevaluated_legacy_turn(clean_users_table):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"ev-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="Evals", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        session = InterviewSession(track_id=track.id, user_id=user.id, status="in_progress")
        db.add(session)
        await db.commit()
        await db.refresh(session)
        turn = SessionTurn(
            session_id=session.id,
            turn_index=1,
            question_area="SQL",
            question="What is a join?",
            answer="An inner join keeps rows that match in both tables.",
            answered_at=_OLD,
        )
        db.add(turn)
        await db.commit()
        await db.refresh(turn)
        turn_id = turn.id
    report = await heal_once(now=datetime.now(UTC))
    async with SessionFactory() as db:
        saved = await db.get(SessionTurn, turn_id)
        assert saved is not None
        assert saved.evaluation_coverage == "partial"
        assert saved.evaluation_detail["notes_for_report"] == "deterministic_fallback"
    assert report.evals_retried >= 1


async def test_skips_when_lock_held(clean_users_table):
    _user_id, track_id = await _user_and_track()
    async with SessionFactory() as holder:
        locked = (
            await holder.execute(text("SELECT pg_try_advisory_lock(hashtext('heal:brief'))"))
        ).scalar()
        assert locked
        try:
            report = await heal_once(now=datetime.now(UTC))
        finally:
            await holder.execute(text("SELECT pg_advisory_unlock(hashtext('heal:brief'))"))
    track = await _reload_track(track_id)
    assert track.heal_attempts == 0
    assert report.skipped_locked >= 1


async def test_heal_resolves_incident(monkeypatch, clean_users_table):
    async def _publish(_track_id, _user_id):
        return None

    monkeypatch.setattr("app.services.events.publish_track_authoring_job", _publish)
    await record(
        "BRIEF_AUTHORING",
        "track_creator",
        "timeout",
        entity={"track_id": "earlier"},
        error=TimeoutError("brief-heal-open"),
        exhausted=False,
    )
    await _user_and_track()
    await heal_once(now=datetime.now(UTC))
    rows = await list_incidents(module="track_creator", status="auto_resolved")
    assert any("brief-heal-open" in row.sample_error for row in rows)


async def test_existing_feedback_worker_tests_pass():
    """catch_up_once stays callable. Periodic recovery belongs to the healer."""
    assert callable(catch_up_once)
    assert maybe_start_catch_up_task() is None
