"""Atomic, configurable rate limits for expensive endpoints.

Every test here drives the real backend against the isolated Mongo test DB —
there is no in-memory limiter to accidentally pass these checks.
"""

import asyncio
import json
import uuid
from datetime import UTC, datetime

import httpx
import pytest
from starlette.requests import Request

from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.mongo import get_mongo_db
from app.db.sqlalchemy import SessionFactory
from app.limits import (
    RATE_LIMIT_COLLECTION,
    check_chat_rate_limit,
    client_ip,
    get_policy,
    incr_window,
    window_key,
)
from app.limits.contracts import LimitScope, PolicyName
from app.main import create_app
from app.models.user import User


@pytest.fixture
async def mongo_db():
    """Fresh rate-limit collection in the dedicated test database."""
    db = get_mongo_db()
    await db[RATE_LIMIT_COLLECTION].delete_many({})
    yield db
    await db[RATE_LIMIT_COLLECTION].delete_many({})


def _window_request(client_host: str, *, forwarded_for: str | None = None) -> Request:
    headers = [(b"host", b"testserver")]
    if forwarded_for is not None:
        headers.append((b"x-forwarded-for", forwarded_for.encode()))
    return Request(
        {
            "type": "http",
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/v1/auth/refresh",
            "raw_path": b"/api/v1/auth/refresh",
            "query_string": b"",
            "headers": headers,
            "client": (client_host, 43210),
            "server": ("testserver", 80),
        }
    )


async def test_limit_allows_under_threshold(mongo_db):
    key = f"limits-test:{uuid.uuid4()}"
    first = await incr_window(mongo_db, key, limit=3, window_seconds=60)
    second = await incr_window(mongo_db, key, limit=3, window_seconds=60)
    assert first.allowed and second.allowed
    assert [first.count, second.count] == [1, 2]
    assert second.remaining == 1


async def test_limit_rejects_over_threshold(mongo_db):
    key = f"limits-test:{uuid.uuid4()}"
    for _ in range(3):
        decision = await incr_window(mongo_db, key, limit=3, window_seconds=60)
        assert decision.allowed
    rejected = await incr_window(mongo_db, key, limit=3, window_seconds=60)
    assert not rejected.allowed
    assert rejected.count == 4
    assert rejected.remaining == 0
    assert 0 < rejected.retry_after <= 60


async def test_window_resets(mongo_db):
    key = f"limits-test:{uuid.uuid4()}"
    now = datetime(2026, 1, 1, tzinfo=UTC)
    for _ in range(3):
        assert (await incr_window(mongo_db, key, limit=3, window_seconds=60, now=now)).allowed
    blocked = await incr_window(
        mongo_db, key, limit=3, window_seconds=60, now=now.replace(second=59)
    )
    assert not blocked.allowed
    # A new fixed-window bucket is a fresh counter; the old doc expires via TTL.
    fresh = await incr_window(
        mongo_db, key, limit=3, window_seconds=60, now=now.replace(minute=1)
    )
    assert fresh.allowed and fresh.count == 1


async def test_concurrent_increments_are_atomic(mongo_db):
    key = f"limits-test:{uuid.uuid4()}"
    decisions = await asyncio.gather(
        *(incr_window(mongo_db, key, limit=100, window_seconds=60) for _ in range(25))
    )
    assert sorted(decision.count for decision in decisions) == list(range(1, 26))
    assert all(decision.allowed for decision in decisions)


async def test_per_user_isolation(mongo_db):
    user_a, user_b = str(uuid.uuid4()), str(uuid.uuid4())
    key_a = window_key(PolicyName.TRACK_CREATE, LimitScope.USER, user_a)
    key_b = window_key(PolicyName.TRACK_CREATE, LimitScope.USER, user_b)
    for key in (key_a, key_a, key_a, key_b):
        await incr_window(mongo_db, key, limit=3, window_seconds=3600)
    a = await incr_window(mongo_db, key_a, limit=3, window_seconds=3600)
    b = await incr_window(mongo_db, key_b, limit=3, window_seconds=3600)
    assert a.count == 4 and not a.allowed
    assert b.count == 2 and b.allowed


async def test_per_ip_isolation(mongo_db):
    ip_a, ip_b = "198.51.100.10", "198.51.100.11"
    key_a = window_key(PolicyName.AUTH_REFRESH, LimitScope.IP, ip_a)
    key_b = window_key(PolicyName.AUTH_REFRESH, LimitScope.IP, ip_b)
    await incr_window(mongo_db, key_a, limit=1, window_seconds=60)
    assert not (await incr_window(mongo_db, key_a, limit=1, window_seconds=60)).allowed
    assert (await incr_window(mongo_db, key_b, limit=1, window_seconds=60)).allowed


def test_untrusted_forwarded_for_is_ignored():
    request = _window_request("198.51.100.20", forwarded_for="203.0.113.7")
    assert client_ip(request, trusted_proxies=[]) == "198.51.100.20"
    # A non-proxy client cannot opt in by naming itself as a trusted proxy.
    assert client_ip(request, trusted_proxies=["203.0.113.7"]) == "198.51.100.20"


def test_trusted_forwarded_for_is_used():
    request = _window_request("10.0.0.5", forwarded_for="203.0.113.7, 10.0.0.5")
    assert client_ip(request, trusted_proxies=["10.0.0.5"]) == "203.0.113.7"
    assert client_ip(request, trusted_proxies=["10.0.0.0/24"]) == "203.0.113.7"


def test_policy_registry_defaults(monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_overrides", "")
    expected = {
        PolicyName.ONBOARDING_CHAT: (20, 60, LimitScope.USER),
        PolicyName.TRACK_CREATE: (10, 3600, LimitScope.USER),
        PolicyName.READINESS: (5, 3600, LimitScope.USER),
        PolicyName.TURN_SUBMIT: (60, 3600, LimitScope.USER),
        PolicyName.AUTH_REFRESH: (30, 60, LimitScope.IP),
    }
    for name, (limit, window, scope) in expected.items():
        policy = get_policy(name)
        assert (policy.limit, policy.window_seconds, policy.scope) == (limit, window, scope)
        assert policy.name == name.value


def test_overrides_are_configurable_per_user_and_per_ip(monkeypatch):
    user_id, ip = str(uuid.uuid4()), "198.51.100.30"
    monkeypatch.setattr(
        get_settings(),
        "rate_limit_overrides",
        json.dumps(
            {
                "policies": {"track_create": {"limit": 7}},
                "users": {user_id: {"track_create": 2}},
                "ips": {ip: {"readiness": {"limit": 1, "window_seconds": 120}}},
            }
        ),
    )
    assert get_policy(PolicyName.TRACK_CREATE).limit == 7
    assert get_policy(PolicyName.TRACK_CREATE, user_id=user_id).limit == 2
    readiness = get_policy(PolicyName.READINESS, ip=ip)
    assert (readiness.limit, readiness.window_seconds) == (1, 120)


async def test_onboarding_chat_limiter_keeps_its_signature(mongo_db):
    """The migrated limiter still takes (mongo_db, user_id, *, limit, window_seconds)."""
    user_id = str(uuid.uuid4())
    assert await check_chat_rate_limit(mongo_db, user_id, limit=2, window_seconds=60) is None
    assert await check_chat_rate_limit(mongo_db, user_id, limit=2, window_seconds=60) is None
    retry = await check_chat_rate_limit(mongo_db, user_id, limit=2, window_seconds=60)
    assert retry is not None and retry > 0


async def test_http_429_uses_app_error_envelope(monkeypatch, clean_users_table, mongo_db):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"rl-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        user_id = str(user.id)

    monkeypatch.setattr(
        get_settings(),
        "rate_limit_overrides",
        json.dumps({"users": {user_id: {"track_create": 1}}}),
    )

    async def fake_create(*_args, **_kwargs):
        return {"track": {"id": str(uuid.uuid4())}}

    monkeypatch.setattr("app.api.v1.tracks.track_service.create_track_with_brief", fake_create)

    app = create_app()
    app.state.mongo_db = mongo_db
    token = create_access_token(user_id)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        payload = {"track_type": "topic", "subject": "Rate limits"}
        first = await client.post("/api/v1/tracks", json=payload, cookies={"ic_access": token})
        second = await client.post("/api/v1/tracks", json=payload, cookies={"ic_access": token})

    assert first.status_code == 201
    assert second.status_code == 429
    body = second.json()
    assert body["code"] == "rate_limited"
    assert body["detail"]
    assert body["retry_after"] > 0
    assert int(second.headers["Retry-After"]) > 0
