"""Provider stats roll up llm_call_logs and stay behind require_admin."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest

from app.admin.insights import provider_stats
from app.core.security import create_access_token
from app.db.mongo import get_mongo_db
from app.db.sqlalchemy import SessionFactory
from app.models.user import User

pytestmark = pytest.mark.asyncio


@pytest.fixture
def admin_env(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "admin_emails", "admin-test@example.com")


async def _user(email: str) -> str:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return create_access_token(str(user.id))


async def test_provider_stats_percentiles_errors_and_fallbacks():
    alias = f"test-alias-{uuid.uuid4()}"
    now = datetime.now(UTC)
    await get_mongo_db().llm_call_logs.insert_many(
        [
            {
                "model": alias,
                "status": "ok",
                "latency_ms": 100,
                "estimated_cost_usd": 0.01,
                "fallback": False,
                "created_at": now,
            },
            {
                "model": alias,
                "status": "ok",
                "latency_ms": 300,
                "estimated_cost_usd": 0.02,
                "fallback": True,
                "created_at": now,
            },
            {
                "model": alias,
                "status": "error",
                "latency_ms": 500,
                "estimated_cost_usd": 0.0,
                "created_at": now,
            },
        ]
    )
    try:
        row = next(item for item in await provider_stats(days=7) if item.alias == alias)
    finally:
        await get_mongo_db().llm_call_logs.delete_many({"model": alias})
    assert row.calls == 3
    assert row.error_rate == round(1 / 3, 4)
    assert row.p50_ms == 300
    assert row.p95_ms == 500
    assert row.cost_usd == 0.03
    assert row.fallback_share == round(1 / 3, 4)


async def test_provider_stats_route_requires_admin(admin_env, clean_users_table):
    from app.main import create_app

    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        logged_out = await client.get("/api/v1/admin/insights/providers")
    assert logged_out.status_code == 401

    token = await _user(f"person-{uuid.uuid4()}@example.com")
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        denied = await client.get("/api/v1/admin/insights/providers", cookies={"ic_access": token})
    assert denied.status_code == 403

    admin = await _user("admin-test@example.com")
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        allowed = await client.get("/api/v1/admin/insights/providers", cookies={"ic_access": admin})
    assert allowed.status_code == 200
    assert isinstance(allowed.json(), list)
