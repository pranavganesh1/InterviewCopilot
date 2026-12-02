"""Admin read-only view of feature flags."""

import uuid

import httpx
import pytest

from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.flags import Flag
from app.models.user import User


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_emails", "admin-test@example.com")


async def _user(email: str) -> str:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email, name="Flags")
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return create_access_token(str(user.id))


async def _get(token: str):
    from app.main import create_app

    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get("/api/v1/admin/flags", cookies={"ic_access": token})


async def test_admin_flags_route_requires_admin(admin_env, clean_users_table):
    token = await _user(f"nonadmin-{uuid.uuid4()}@example.com")
    resp = await _get(token)
    assert resp.status_code == 403


async def test_admin_flags_route_lists_all(admin_env, clean_users_table):
    token = await _user("admin-test@example.com")
    resp = await _get(token)
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == {flag.value for flag in Flag}
    assert len(body) == len(Flag)
    assert all(isinstance(value, bool) for value in body.values())
