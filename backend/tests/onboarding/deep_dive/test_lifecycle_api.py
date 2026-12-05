"""Deep-dive status, start, skip, and the resume-upload trigger."""

import json
import uuid

import httpx
import pytest

from app.core.security import create_access_token
from app.db.mongo import get_mongo_db
from app.db.sqlalchemy import SessionFactory
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.models.vault import VaultItem
from app.onboarding.deep_dive import get_active, on_resume_processed

pytestmark = pytest.mark.asyncio


def _client(app) -> httpx.AsyncClient:
    app.state.mongo_db = get_mongo_db()
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


async def _user_with_project() -> tuple[str, str]:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"life-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        session.add(
            VaultItem(
                user_id=user.id,
                category="project",
                title="Robot",
                details={},
                source="resume",
            )
        )
        await session.commit()
        return str(user.id), create_access_token(str(user.id))


async def test_status_show_for_existing_user_without_run(clean_users_table):
    from app.main import create_app

    _uid, token = await _user_with_project()
    async with _client(create_app()) as client:
        response = await client.get(
            "/api/v1/onboarding/deep-dive/status", cookies={"ic_access": token}
        )
    assert response.status_code == 200
    body = response.json()
    assert body["prompt"] == "show"
    assert body["active_run"] is None


async def test_start_creates_conversation_and_first_question(clean_users_table):
    from app.main import create_app

    _uid, token = await _user_with_project()
    async with _client(create_app()) as client:
        response = await client.post(
            "/api/v1/onboarding/deep-dive/start", cookies={"ic_access": token}
        )
    assert response.status_code == 200
    body = response.json()
    assert body["run_id"]
    assert body["conversation_id"]
    assert "Robot" in body["first_message"]


async def test_continue_restores_deep_dive_and_keeps_streamed_reply(clean_users_table):
    from app.main import create_app

    _uid, token = await _user_with_project()
    async with _client(create_app()) as client:
        client.cookies.set("ic_access", token)
        started = (await client.post("/api/v1/onboarding/deep-dive/start")).json()
        turn = await client.post(
            "/api/v1/onboarding/chat/stream",
            json={"message": "okay", "message_id": str(uuid.uuid4())},
        )
        assert turn.status_code == 200
        final = next(
            block for block in turn.text.split("\n\n") if block.startswith("event: final\n")
        )
        reply = json.loads(final.split("data: ", 1)[1])["reply"]
        assert "Robot" in reply
        fresh = await client.post("/api/v1/onboarding/conversations")
        assert fresh.status_code == 200
        assert fresh.json()["conversation_mode"] != "deep_dive"

        continued = (await client.post("/api/v1/onboarding/deep-dive/start")).json()
        assert continued["run_id"] == started["run_id"]
        assert continued["conversation_id"] == started["conversation_id"]
        state = (await client.get("/api/v1/onboarding/state")).json()
        assert state["conversation_mode"] == "deep_dive"
        assert state["messages"][-1]["content"] == reply


async def test_skip_hides_prompt(clean_users_table):
    from app.main import create_app

    _uid, token = await _user_with_project()
    app = create_app()
    async with _client(app) as client:
        await client.post("/api/v1/onboarding/deep-dive/start", cookies={"ic_access": token})
        skipped = await client.post(
            "/api/v1/onboarding/deep-dive/skip", cookies={"ic_access": token}
        )
        status = await client.get(
            "/api/v1/onboarding/deep-dive/status", cookies={"ic_access": token}
        )
    assert skipped.status_code == 200
    assert status.json()["prompt"] == "hidden"


async def test_dismiss_hides_prompt(clean_users_table):
    from app.main import create_app

    _uid, token = await _user_with_project()
    async with _client(create_app()) as client:
        dismissed = await client.post(
            "/api/v1/onboarding/deep-dive/dismiss-prompt", cookies={"ic_access": token}
        )
        status = await client.get(
            "/api/v1/onboarding/deep-dive/status", cookies={"ic_access": token}
        )
    assert dismissed.status_code == 200
    assert status.json()["prompt"] == "hidden"


async def test_resume_upload_supersedes_and_shows_prompt_again(clean_users_table):
    from app.main import create_app

    uid, token = await _user_with_project()
    app = create_app()
    async with _client(app) as client:
        await client.post("/api/v1/onboarding/deep-dive/start", cookies={"ic_access": token})
        await on_resume_processed(get_mongo_db(), uid, "resume-new")
        status = await client.get(
            "/api/v1/onboarding/deep-dive/status", cookies={"ic_access": token}
        )
    assert await get_active(get_mongo_db(), uid) is None
    assert status.json()["prompt"] == "show"


async def test_flag_off_404(clean_users_table, monkeypatch):
    from app.main import create_app

    monkeypatch.setattr("app.onboarding.deep_dive._lifecycle.is_enabled", lambda _flag: False)
    _uid, token = await _user_with_project()
    async with _client(create_app()) as client:
        response = await client.get(
            "/api/v1/onboarding/deep-dive/status", cookies={"ic_access": token}
        )
    assert response.status_code == 404


async def test_interview_start_not_blocked_by_deep_dive(clean_users_table):
    from app.main import create_app

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"go-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        session.add(track)
        await session.commit()
        await session.refresh(track)
        session.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "DSA",
                    "competencies": [
                        {"name": "Arrays", "description": "arrays", "importance": "core"}
                    ],
                    "question_areas": [{"topic": "Hashmaps", "guidance": "collisions"}],
                },
            )
        )
        await session.commit()
        token = create_access_token(str(user.id))
        track_id = track.id
        uid = str(user.id)
    app = create_app()
    async with _client(app) as client:
        await client.post("/api/v1/onboarding/deep-dive/start", cookies={"ic_access": token})
        started = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            cookies={"ic_access": token},
            json={"mode": "strict", "duration_minutes": 30},
        )
    assert started.status_code == 201
    assert await get_active(get_mongo_db(), uid) is not None
