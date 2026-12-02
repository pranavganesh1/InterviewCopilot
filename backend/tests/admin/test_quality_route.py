"""Quality series stays behind require_admin and returns seeded daily rows."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest
from sqlalchemy import delete

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.models.analytics import AnalyticsDaily
from app.models.user import User

pytestmark = pytest.mark.asyncio

METRIC = "quality_probe"


@pytest.fixture
def admin_env(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "admin_emails", "admin-quality@example.com")


async def _user(email: str) -> str:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return create_access_token(str(user.id))


async def test_quality_route_requires_admin_and_returns_rows(admin_env, clean_users_table):
    from app.main import create_app

    today = datetime.now(UTC).date()
    async with SessionFactory() as session:
        session.add(
            AnalyticsDaily(day=today, metric=METRIC, dimension="interview-chat|default", value=0.25)
        )
        session.add(
            AnalyticsDaily(
                day=today,
                metric="eval_vague_accepted_rate",
                dimension="interview-chat|default",
                value=0.5,
            )
        )
        await session.commit()
    try:
        app = create_app()
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            logged_out = await client.get("/api/v1/admin/insights/quality")
        assert logged_out.status_code == 401

        token = await _user(f"person-{uuid.uuid4()}@example.com")
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            denied = await client.get(
                "/api/v1/admin/insights/quality", cookies={"ic_access": token}
            )
        assert denied.status_code == 403

        admin = await _user("admin-quality@example.com")
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            allowed = await client.get(
                "/api/v1/admin/insights/quality?days=30", cookies={"ic_access": admin}
            )
        assert allowed.status_code == 200
        body = allowed.json()
        point = next(item for item in body["points"] if item["metric"] == METRIC)
        assert point["dimension"] == "interview-chat|default"
        assert point["value"] == 0.25
        assert any(item["metric"] == "eval_vague_accepted_rate" for item in body["evals"])
    finally:
        async with SessionFactory() as session:
            await session.execute(delete(AnalyticsDaily).where(AnalyticsDaily.metric == METRIC))
            await session.execute(
                delete(AnalyticsDaily).where(AnalyticsDaily.metric == "eval_vague_accepted_rate")
            )
            await session.commit()
