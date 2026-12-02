"""Background jobs stop at needs_key for keyless owners and resume when a key is saved."""

import json
import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import delete, select

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.interview.concept_graph import backfill_one
from app.llm_access import OrderEntry, requeue_needs_key, save_order
from app.main import create_app
from app.models.feedback import FeedbackReport, ProgressionState
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.provider_credential import ProviderCredentialRow
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.resilience.healer import heal_once
from app.services import feedback_service, track_service
from app.workers import feedback_worker
from tests.test_feedback_service import _make_completed_strict_session

pytestmark = pytest.mark.asyncio

_OLD = datetime.now(UTC) - timedelta(minutes=30)
GEMINI_KEY = "AIzaSyNeedsKeyTestKey1234567"


@pytest.fixture(autouse=True)
async def _live_and_clean(monkeypatch, clean_users_table):
    monkeypatch.setenv("LLM_MODE", "live")
    yield
    async with SessionFactory() as db:
        for model in (LlmModelOrderRow, AppSettingRow, ProviderCredentialRow):
            await db.execute(delete(model))
        await db.commit()


@pytest.fixture
def published(monkeypatch):
    calls: dict[str, list] = {"authoring": [], "backfill": [], "feedback": []}

    async def authoring(track_id, user_id):
        calls["authoring"].append(str(track_id))

    async def backfill(track_id):
        calls["backfill"].append(str(track_id))

    async def feedback(session_id, track_id, user_id, nc=None):
        calls["feedback"].append(str(session_id))

    monkeypatch.setattr("app.services.events.publish_track_authoring_job", authoring)
    monkeypatch.setattr("app.services.events.publish_graph_backfill", backfill)
    monkeypatch.setattr("app.services.events.publish_feedback_job", feedback)
    return calls


async def _user(*, paid: bool = False) -> User:
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}", email=f"nk-{uuid.uuid4()}@example.com", is_paid=paid
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user


async def _track(user_id, **fields) -> Track:
    values = {
        "user_id": user_id,
        "track_type": "topic",
        "subject": "DSA",
        "brief_status": "authoring",
        "created_at": _OLD,
    }
    values.update(fields)
    async with SessionFactory() as db:
        track = Track(**values)
        db.add(track)
        await db.commit()
        await db.refresh(track)
        return track


async def _reload(track_id) -> Track:
    async with SessionFactory() as db:
        track = await db.get(Track, track_id)
        assert track is not None
        return track


async def test_authoring_without_keys_sets_needs_key(monkeypatch):
    user = await _user()
    track = await _track(user.id)
    notified: list = []

    async def notify(notification):
        notified.append(notification)

    monkeypatch.setattr("app.notifications.notify", notify)
    result = await feedback_worker.process_authoring_event(
        json.dumps({"track_id": str(track.id), "user_id": str(user.id)}).encode()
    )
    assert result == {"needs_key": True}
    fresh = await _reload(track.id)
    assert fresh.brief_status == "needs_key"
    assert fresh.heal_attempts == 0
    assert notified == []  # no "brief ready" notice
    async with SessionFactory() as db:
        briefs = (await db.execute(select(InterviewBrief))).scalars().all()
    assert briefs == []


async def test_other_authoring_failures_keep_the_failed_path(monkeypatch):
    user = await _user()
    track = await _track(user.id)

    async def boom(**kwargs):
        raise RuntimeError("llm exploded")

    monkeypatch.setattr("app.services.track_service.build_track_creator_brief", boom)
    async with SessionFactory() as db:
        with pytest.raises(RuntimeError):
            await track_service.author_brief_for_track(db, track.id)
    assert (await _reload(track.id)).brief_status == "authoring"  # the healer retries it


async def test_track_api_decides_the_recovery_action():
    user = await _user()
    stalled = await _track(user.id, brief_status="needs_key")
    failed = await _track(user.id, brief_status="failed")
    graph = await _track(user.id, brief_status="ready", graph_status="needs_key")
    ok = await _track(user.id, brief_status="ready", graph_status="ready")
    app = create_app()
    token = create_access_token(str(user.id))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/tracks", cookies={"ic_access": token})
    assert response.status_code == 200, response.text
    by_id = {row["id"]: row for row in response.json()}
    assert by_id[str(stalled.id)]["recovery"] == "add_key"
    assert by_id[str(graph.id)]["recovery"] == "add_key"
    assert by_id[str(failed.id)]["recovery"] == "retry"
    assert by_id[str(ok.id)]["recovery"] is None


async def test_feedback_without_keys_sets_needs_key(monkeypatch):
    session_id = await _make_completed_strict_session()
    notified: list = []

    async def notify(notification):
        notified.append(notification)

    monkeypatch.setattr("app.notifications.notify", notify)
    result = await feedback_worker.process_event(
        json.dumps({"session_id": str(session_id), "job_id": "j1"}).encode()
    )
    assert result["needs_key"] is True
    assert result["report"]["status"] == "needs_key"
    assert result["progression"] is None
    assert notified == []  # not "report ready"
    async with SessionFactory() as db:
        report = (await db.execute(select(FeedbackReport))).scalar_one()
        progression = (await db.execute(select(ProgressionState))).scalars().all()
    assert report.status == "needs_key"
    assert report.content["question_assessments"]  # still grounded in saved evaluations
    assert progression == []


async def test_report_api_returns_the_decided_status():
    session_id = await _make_completed_strict_session()
    async with SessionFactory() as db:
        await feedback_service.process_session_feedback(db, session_id)
        report = (await db.execute(select(FeedbackReport))).scalar_one()
        user_id = report.user_id
    app = create_app()
    token = create_access_token(str(user_id))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/sessions/{session_id}/report", cookies={"ic_access": token}
        )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "needs_key"


async def test_graph_backfill_without_keys_sets_needs_key_and_burns_no_heal():
    user = await _user()
    track = await _track(user.id, brief_status="ready", graph_status="queued")
    async with SessionFactory() as db:
        db.add(InterviewBrief(track_id=track.id, version=1, content={"question_areas": ["A"]}))
        await db.commit()
    async with SessionFactory() as db:
        assert await backfill_one(db, track.id) == "needs_key"
    fresh = await _reload(track.id)
    assert (fresh.graph_status, fresh.heal_attempts) == ("needs_key", 0)


async def test_healer_ignores_needs_key(published):
    user = await _user()
    stalled = await _track(user.id, brief_status="needs_key")
    graph = await _track(user.id, brief_status="ready", graph_status="needs_key")
    session_id = await _make_completed_strict_session()
    async with SessionFactory() as db:
        await feedback_service.process_session_feedback(db, session_id)  # -> needs_key report
    published["feedback"].clear()
    async with SessionFactory() as db:
        from app.models.interview import InterviewSession

        sess = await db.get(InterviewSession, session_id)
        sess.completed_at = _OLD
        await db.commit()
    await heal_once(now=datetime.now(UTC))
    assert published == {"authoring": [], "backfill": [], "feedback": []}
    assert (await _reload(stalled.id)).brief_status == "needs_key"
    assert (await _reload(stalled.id)).heal_attempts == 0
    assert (await _reload(graph.id)).graph_status == "needs_key"


async def test_saving_key_requeues_needs_key_jobs(published):
    user = await _user()
    stalled = await _track(user.id, brief_status="needs_key", heal_attempts=2)
    graph = await _track(user.id, brief_status="ready", graph_status="needs_key")
    session_id = await _make_completed_strict_session()
    async with SessionFactory() as db:
        await feedback_service.process_session_feedback(db, session_id)
        report = (await db.execute(select(FeedbackReport))).scalar_one()
        report_user = report.user_id
    owner = await _user()
    other_stalled = await _track(owner.id, brief_status="needs_key")
    await save_order(owner.id, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    # Another user's stalled job and report must stay untouched.
    published["feedback"].clear()

    app = create_app()
    token = create_access_token(str(owner.id))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.put(
            "/api/v1/providers/me/gemini",
            json={"api_key": GEMINI_KEY},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200, response.text
    assert published["authoring"] == [str(other_stalled.id)]
    assert (await _reload(other_stalled.id)).brief_status == "authoring"
    assert (await _reload(stalled.id)).brief_status == "needs_key"
    assert (await _reload(graph.id)).graph_status == "needs_key"
    async with SessionFactory() as db:
        status = (await db.execute(select(FeedbackReport.status))).scalar_one()
    assert status == "needs_key"
    assert report_user != owner.id


async def test_requeue_resumes_briefs_graphs_and_reports(published):
    user = await _user()
    brief = await _track(user.id, brief_status="needs_key", heal_attempts=2)
    graph = await _track(user.id, brief_status="ready", graph_status="needs_key")
    done = await _track(user.id, brief_status="ready", graph_status="ready")
    async with SessionFactory() as db:
        track = await _track(user.id, brief_status="ready", graph_status="ready")
        from app.models.interview import InterviewSession

        sess = InterviewSession(
            track_id=track.id, user_id=user.id, mode="strict", status="completed"
        )
        db.add(sess)
        await db.commit()
        await db.refresh(sess)
        db.add(
            FeedbackReport(
                session_id=sess.id,
                track_id=track.id,
                user_id=user.id,
                content={},
                status="needs_key",
            )
        )
        await db.commit()
        session_id = sess.id

    # No usable model yet: nothing is queued and nothing changes.
    assert await requeue_needs_key(user.id) == 0
    assert (await _reload(brief.id)).brief_status == "needs_key"

    await save_order(user.id, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    async with SessionFactory() as db:
        from app.providers import ProviderCredential, upsert_credential

        await upsert_credential(
            db,
            credential=ProviderCredential(provider="gemini", api_key=GEMINI_KEY),
            user_id=user.id,
        )
    assert await requeue_needs_key(user.id) == 3
    fresh_brief = await _reload(brief.id)
    assert (fresh_brief.brief_status, fresh_brief.heal_attempts) == ("authoring", 0)
    assert (await _reload(graph.id)).graph_status == "queued"
    assert (await _reload(done.id)).graph_status == "ready"
    assert published["authoring"] == [str(brief.id)]
    assert published["backfill"] == [str(graph.id)]
    assert published["feedback"] == [str(session_id)]
    async with SessionFactory() as db:
        assert (await db.execute(select(FeedbackReport.status))).scalar_one() == "pending"
    # Idempotent: nothing is left to queue.
    assert await requeue_needs_key(user.id) == 0
