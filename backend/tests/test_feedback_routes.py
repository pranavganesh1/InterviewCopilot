import uuid

import httpx
import pytest

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.feedback import FeedbackReport, ProgressionState
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User


async def _setup_completed_session_with_report():
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"fr-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        session.add(track)
        await session.commit()
        await session.refresh(track)
        s = InterviewSession(track_id=track.id, user_id=user.id, mode="strict", status="completed")
        session.add(s)
        await session.commit()
        await session.refresh(s)
        session.add(
            FeedbackReport(
                session_id=s.id,
                track_id=track.id,
                user_id=user.id,
                content={"summary_overview": "Did well.", "coverage_status": "PARTIAL"},
            )
        )
        session.add(ProgressionState(track_id=track.id, strict_completed=1, guided_state="LOCKED"))
        await session.commit()
        return user.id, s.id, track.id


@pytest.mark.asyncio
async def test_report_route(clean_users_table):
    user_id, session_id, _ = await _setup_completed_session_with_report()
    app = create_app()
    from app.db.mongo import get_mongo_db

    app.state.mongo_db = get_mongo_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(
            f"/api/v1/sessions/{session_id}/report",
            cookies={"ic_access": create_access_token(str(user_id))},
        )
    assert r.status_code == 200
    assert r.json()["content"]["summary_overview"] == "Did well."


@pytest.mark.asyncio
async def test_report_404_when_missing(clean_users_table):
    user_id, session_id, _ = await _setup_completed_session_with_report()
    async with SessionFactory() as session:
        # delete the report to simulate the worker not having run yet
        from sqlalchemy import delete

        await session.execute(delete(FeedbackReport))
        await session.commit()

    app = create_app()
    from app.db.mongo import get_mongo_db

    app.state.mongo_db = get_mongo_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(
            f"/api/v1/sessions/{session_id}/report",
            cookies={"ic_access": create_access_token(str(user_id))},
        )
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_progression_route(clean_users_table):
    user_id, _, track_id = await _setup_completed_session_with_report()
    app = create_app()
    from app.db.mongo import get_mongo_db

    app.state.mongo_db = get_mongo_db()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(
            f"/api/v1/tracks/{track_id}/progression",
            cookies={"ic_access": create_access_token(str(user_id))},
        )
    assert r.status_code == 200
    body = r.json()
    assert body["strict_completed"] == 1
    assert body["guided_state"] == "LOCKED"


@pytest.mark.asyncio
async def test_report_requires_auth():
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(f"/api/v1/sessions/{uuid.uuid4()}/report")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_owner_practice_export(clean_users_table):
    uid, sid, tid = await _setup_completed_session_with_report()
    other = await _setup_completed_session_with_report()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://test"
    ) as client:
        path = "/api/v1/auth/me/export"
        stale = await client.get(
            path,
            headers={"X-Expected-Account": str(other[0])},
            cookies={"ic_access": create_access_token(str(uid))},
        )
        assert stale.status_code == 409
        assert (await client.get(path)).status_code == 401
        resp = await client.get(path, cookies={"ic_access": create_access_token(str(uid))})
    assert resp.status_code == 200
    assert "no-store" in resp.headers["cache-control"]
    assert [t["id"] for t in resp.json()["tracks"]] == [str(tid)]
    assert [s["id"] for s in resp.json()["sessions"]] == [str(sid)]
    for secret in [*other, "google_sub", "token_version", "hire_signal", "question_plan"]:
        assert str(secret) not in resp.text


@pytest.mark.asyncio
async def test_revision_is_private_and_preserves_historic_brief(clean_users_table):
    from app.models.track import InterviewBrief
    from app.services.track_service import get_track_with_brief, session_brief_version

    uid, sid, tid = await _setup_completed_session_with_report()
    other, _, _ = await _setup_completed_session_with_report()
    async with SessionFactory() as db:
        db.add(
            InterviewBrief(
                track_id=tid,
                version=1,
                content={"summary": "Backend", "question_bank": [{"correct_index": 3}]},
            )
        )
        await db.commit()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()), base_url="http://test"
    ) as client:
        path = f"/api/v1/tracks/{tid}/brief"
        patch = {
            "version": 1,
            "summary": "Platform engineering",
            "candidate_angle_notes": "API design",
        }
        denied = await client.patch(
            path, json=patch, cookies={"ic_access": create_access_token(str(other))}
        )
        assert denied.status_code == 404
        client.cookies.set("ic_access", create_access_token(str(uid)))
        saved = await client.patch(path, json=patch)
        assert saved.status_code == 200
        assert saved.json()["version"] == 2
        assert "correct_index" not in saved.text
        assert (await client.patch(path, json=patch)).status_code == 409
        report = await client.get(f"/api/v1/sessions/{sid}/report")
        assert report.json()["brief_version"] == 1
    async with SessionFactory() as db:
        user = await db.get(User, uid)
        session = await db.get(InterviewSession, sid)
        legacy = await get_track_with_brief(db, user, tid, version=session_brief_version(session))
        assert legacy["brief"]["content"]["summary"] == "Backend"
        current = await get_track_with_brief(db, user, tid)
        assert current["brief"]["content"]["summary"] == "Platform engineering"
        assert current["brief"]["content"]["question_bank"][0]["correct_index"] == 3
