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
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import Request

from app.core.config import get_settings
from app.core.errors import AppError, app_error_handler, http_exception_handler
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
from app.services import readiness as readiness_service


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
    fresh = await incr_window(mongo_db, key, limit=3, window_seconds=60, now=now.replace(minute=1))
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
        PolicyName.PRACTICE_EXPORT: (10, 3600, LimitScope.USER),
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


# --- /auth/refresh is rate limited (IP scope, auth_refresh policy) ----------


async def test_auth_refresh_is_rate_limited_by_ip(monkeypatch, clean_users_table, mongo_db):
    monkeypatch.setattr(
        get_settings(),
        "rate_limit_overrides",
        json.dumps({"policies": {"auth_refresh": {"limit": 1}}}),
    )

    app = create_app()
    app.state.mongo_db = mongo_db
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        first = await client.post("/api/v1/auth/refresh")
        second = await client.post("/api/v1/auth/refresh")

    # No refresh token -> 401, but the attempt still consumes one unit.
    assert first.status_code == 401
    assert second.status_code == 429
    body = second.json()
    assert body["code"] == "rate_limited"
    assert body["retry_after"] > 0
    assert int(second.headers["Retry-After"]) > 0


def test_auth_refresh_policy_is_unchanged():
    """Keep the auth_refresh policy: 30/min, IP-scoped."""
    policy = get_policy(PolicyName.AUTH_REFRESH)
    assert (policy.limit, policy.window_seconds, policy.scope) == (30, 60, LimitScope.IP)


# --- Unified 429 envelope + Retry-After -------------------------------------


async def test_raw_http_429_is_unified_and_sets_retry_after():
    """Raw HTTPException(429) is routed through the AppError envelope."""
    request = _window_request("203.0.113.5")
    exc = StarletteHTTPException(
        status_code=429,
        detail={"message": "slow down", "cause": "rate_limited", "retry_after_seconds": 7},
    )
    response = await http_exception_handler(request, exc)
    body = json.loads(response.body)
    assert response.status_code == 429
    assert body["code"] == "rate_limited"
    assert body["detail"] == {
        "message": "slow down",
        "cause": "rate_limited",
        "retry_after_seconds": 7,
    }
    assert body["retry_after"] == 7
    assert response.headers["Retry-After"] == "7"


async def test_raw_http_429_matches_app_error_shape():
    """One shape for every 429: {detail, code='rate_limited', retry_after} + Retry-After."""
    request = _window_request("203.0.113.5")
    raw = await http_exception_handler(
        request,
        StarletteHTTPException(
            status_code=429,
            detail={"message": "x", "retry_after_seconds": 4},
        ),
    )
    app_err = await app_error_handler(
        request,
        AppError(code="rate_limited", message={"message": "x"}, status_code=429, retry_after=4),
    )
    raw_body = json.loads(raw.body)
    app_body = json.loads(app_err.body)
    for body in (raw_body, app_body):
        assert body["code"] == "rate_limited"
        assert body["retry_after"] == 4
        assert "detail" in body
    assert raw.headers["Retry-After"] == app_err.headers["Retry-After"] == "4"


async def test_interviews_style_llm_429_is_unified():
    """Interviews routes' LLM rate-limit 429s produce the unified AppError shape."""
    request = _window_request("203.0.113.5")
    exc = StarletteHTTPException(
        status_code=429,
        detail={
            "message": "Temporary request limit reached. Please retry in about 20 seconds.",
            "cause": "rate_limited",
            "retry_after_seconds": 20,
        },
    )
    response = await http_exception_handler(request, exc)
    body = json.loads(response.body)
    assert response.status_code == 429
    assert body["code"] == "rate_limited"
    assert body["retry_after"] == 20
    assert response.headers["Retry-After"] == "20"


async def test_app_error_429_still_sets_retry_after():
    request = _window_request("203.0.113.5")
    response = await app_error_handler(
        request,
        AppError(code="rate_limited", message="slow", status_code=429, retry_after=9),
    )
    body = json.loads(response.body)
    assert body["code"] == "rate_limited"
    assert body["retry_after"] == 9
    assert response.headers["Retry-After"] == "9"


# --- X-Forwarded-For right->left walking; only trusted proxies are trusted --


def test_xff_first_hop_spoofing_is_rejected():
    """Attacker-supplied leftmost hop is not trusted; take the last untrusted hop."""
    request = _window_request("10.0.0.2", forwarded_for="9.9.9.9, 198.51.100.7")
    assert client_ip(request, trusted_proxies=["10.0.0.2"]) == "198.51.100.7"


def test_xff_walks_right_to_left_skipping_trusted_proxies():
    request = _window_request("10.0.0.3", forwarded_for="203.0.113.7, 10.0.0.2, 10.0.0.3")
    proxies = ["10.0.0.2", "10.0.0.3"]
    assert client_ip(request, trusted_proxies=proxies) == "203.0.113.7"
    # CIDRs are honoured when skipping trusted hops.
    assert client_ip(request, trusted_proxies=["10.0.0.0/24"]) == "203.0.113.7"


def test_xff_only_trusted_from_configured_trusted_proxies(monkeypatch):
    request = _window_request("192.0.2.1", forwarded_for="203.0.113.7, 10.0.0.2")
    # No configured proxies -> XFF ignored entirely, peer wins.
    assert client_ip(request, trusted_proxies=[]) == "192.0.2.1"
    # XFF from an untrusted peer is ignored even if a hop names a proxy.
    assert client_ip(request, trusted_proxies=["10.0.0.2"]) == "192.0.2.1"
    # Configure via settings when no explicit list is passed; peer is trusted.
    proxied = _window_request("10.0.0.2", forwarded_for="203.0.113.7, 10.0.0.2")
    monkeypatch.setattr(get_settings(), "rate_limit_trusted_proxies", "10.0.0.2")
    assert client_ip(proxied) == "203.0.113.7"


# --- Readiness no longer keeps a process-local inner rate limiter -----------


async def test_readiness_has_no_inner_rate_limiter(monkeypatch):
    """Inner non-atomic double counting removed; outer atomic rate_limit owns 429s."""
    assert not hasattr(readiness_service, "check_rate_limit")

    async def _no_llm(**_kwargs):
        return None

    monkeypatch.setattr(readiness_service, "_llm_enrich", _no_llm)
    readiness_service._memory_cache.clear()

    class _Item:
        id = "a"
        category = "project"
        title = "Router"
        details = {"note": "Built a router serving 10k users using Prometheus"}
        updated_at = ""

    for _ in range(3):
        # Never raises PermissionError("rate_limited"); no inner 429.
        result = await readiness_service.run_readiness(
            items=[_Item()],
            user_id="u-no-inner-limit",
            mongo_db=None,
            refresh=True,
        )
        assert result.empty is False
