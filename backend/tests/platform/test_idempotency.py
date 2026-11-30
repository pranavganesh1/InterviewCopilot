"""Idempotency-Key replays a stored response and rejects a reused key."""

import uuid

import httpx
from mongomock_motor import AsyncMongoMockClient

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.user import User

_CALLS = {"n": 0}


async def _user() -> str:
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}",
            email=f"idemp-{uuid.uuid4()}@example.com",
            name="Idemp",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return str(user.id)


def _app():
    app = create_app()
    app.state.mongo_db = AsyncMongoMockClient()[f"idemp_{uuid.uuid4().hex}"]
    return app


async def _client(app, user_id: str):
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    client.cookies.set("ic_access", create_access_token(user_id))
    return client


def _patch_chat(monkeypatch):
    async def _noop(*_args, **_kwargs):
        return None

    async def _chat(*_args, **_kwargs):
        _CALLS["n"] += 1
        return {"reply": "ok", "n": _CALLS["n"]}

    monkeypatch.setattr("app.api.v1.onboarding.onboarding_service.ensure_review_opener", _noop)
    monkeypatch.setattr("app.api.v1.onboarding.onboarding_service.ensure_goals_intro", _noop)
    monkeypatch.setattr("app.api.v1.onboarding.onboarding_service.chat", _chat)


async def test_same_key_same_body_replays(clean_users_table, monkeypatch):
    _CALLS["n"] = 0
    _patch_chat(monkeypatch)
    user_id = await _user()
    app = _app()
    async with await _client(app, user_id) as client:
        headers = {"Idempotency-Key": "same-key"}
        first = await client.post(
            "/api/v1/onboarding/chat", json={"message": "hello"}, headers=headers
        )
        second = await client.post(
            "/api/v1/onboarding/chat", json={"message": "hello"}, headers=headers
        )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.headers.get("idempotent-replay") == "true"
    assert second.json() == first.json()
    assert _CALLS["n"] == 1


async def test_same_key_different_body_409(clean_users_table, monkeypatch):
    _CALLS["n"] = 0
    _patch_chat(monkeypatch)
    user_id = await _user()
    app = _app()
    async with await _client(app, user_id) as client:
        headers = {"Idempotency-Key": "body-key"}
        await client.post("/api/v1/onboarding/chat", json={"message": "one"}, headers=headers)
        reused = await client.post(
            "/api/v1/onboarding/chat", json={"message": "two"}, headers=headers
        )
    assert reused.status_code == 409
    assert reused.json()["detail"] == "idempotency_key_reused"


async def test_no_key_behaves_as_before(clean_users_table, monkeypatch):
    _CALLS["n"] = 0
    _patch_chat(monkeypatch)
    user_id = await _user()
    app = _app()
    async with await _client(app, user_id) as client:
        await client.post("/api/v1/onboarding/chat", json={"message": "hello"})
        await client.post("/api/v1/onboarding/chat", json={"message": "hello"})
    assert _CALLS["n"] == 2
