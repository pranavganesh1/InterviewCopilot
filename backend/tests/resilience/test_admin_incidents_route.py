"""Admin incident routes reject non-admins and filter by status."""

import uuid

import httpx
import pytest

from app.core.security import create_access_token
from app.db.mongo import get_mongo_db
from app.db.sqlalchemy import SessionFactory
from app.models.user import User
from app.resilience.incidents import record
from app.resilience.incidents.contracts import COLLECTION

pytestmark = pytest.mark.asyncio


@pytest.fixture
def admin_env(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setattr(get_settings(), "admin_emails", "admin-test@example.com")


async def _wipe() -> None:
    await get_mongo_db()[COLLECTION].delete_many({})


async def _user(email: str) -> str:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return create_access_token(str(user.id))


def _client(app: object) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    )


async def test_admin_routes_require_admin(admin_env, clean_users_table):
    from app.main import create_app

    app = create_app()
    async with _client(app) as client:
        logged_out = await client.get("/api/v1/admin/incidents")
        summary = await client.get("/api/v1/admin/incidents/summary")
    assert logged_out.status_code == 401
    assert summary.status_code == 401

    token = await _user(f"person-{uuid.uuid4()}@example.com")
    async with _client(app) as client:
        denied = await client.get("/api/v1/admin/incidents", cookies={"ic_access": token})
    assert denied.status_code == 403


async def test_admin_list_filters_by_status(admin_env, clean_users_table):
    await _wipe()
    await record(
        "NATS_PUBLISH",
        "events",
        "connection",
        entity={"subject": "a"},
        error=ConnectionError("nats"),
        exhausted=False,
    )
    await record(
        "DB_WRITE",
        "events",
        "connection",
        entity={"subject": "a"},
        error=ConnectionError("db"),
        exhausted=True,
    )
    token = await _user("admin-test@example.com")
    from app.main import create_app

    app = create_app()
    async with _client(app) as client:
        response = await client.get(
            "/api/v1/admin/incidents",
            params={"status": "exhausted", "module": "events"},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["status"] == "exhausted"
    assert body[0]["phase"] == "DB_WRITE"
