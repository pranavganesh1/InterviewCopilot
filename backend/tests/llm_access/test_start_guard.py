"""Starting an interview with no usable model is refused up front."""

import httpx
import pytest

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.llm_access import LlmNotConfigured, OrderEntry, save_order
from app.main import create_app
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.providers import ProviderCredential, upsert_credential
from app.services.interview_service import _require_usable_model as real_guard

pytestmark = pytest.mark.asyncio


@pytest.fixture(autouse=True)
def _real_guard_in_live_mode(monkeypatch):
    monkeypatch.setattr("app.services.interview_service._require_usable_model", real_guard)
    monkeypatch.setenv("LLM_MODE", "live")


async def _user_with_track() -> tuple[User, Track]:
    async with SessionFactory() as db:
        import uuid

        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={"summary": "s", "competencies": [], "question_areas": []},
            )
        )
        await db.commit()
        return user, track


async def _start(user, track):
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": create_access_token(str(user.id))},
    ) as client:
        return await client.post(f"/api/v1/tracks/{track.id}/sessions")


async def test_start_without_a_usable_model_is_a_409_at_once():
    user, track = await _user_with_track()
    response = await _start(user, track)
    assert response.status_code == 409, response.text
    body = response.json()
    assert body["code"] == "llm_not_configured"
    assert "Profile" in body["detail"]


async def test_the_guard_passes_once_the_user_has_a_usable_key():
    user, _track = await _user_with_track()
    with pytest.raises(LlmNotConfigured):
        await real_guard(user.id)
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            credential=ProviderCredential(provider="gemini", api_key="AIzaSyStartGuardKey123456"),
            user_id=user.id,
        )
    await real_guard(user.id)  # a key with no order resolves with the default model
    await save_order(user.id, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    await real_guard(user.id)


async def test_the_guard_is_skipped_in_mock_mode(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    user, _track = await _user_with_track()
    await real_guard(user.id)
