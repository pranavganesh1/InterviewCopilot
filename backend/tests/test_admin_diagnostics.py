"""Admin diagnostics endpoint: read-only, redacted, admin-only."""

import uuid

import httpx
import pytest

from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.user import User

DIAGNOSTICS_PATH = "/api/v1/admin/diagnostics"


@pytest.fixture
def admin_env(monkeypatch):
    """Point ADMIN_EMAILS at a known address for these tests."""
    monkeypatch.setattr(get_settings(), "admin_emails", "diag-admin@example.com")


async def _make_user_token(email: str) -> str:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return create_access_token(str(user.id))


async def _get_diagnostics(*, token: str | None = None) -> httpx.Response:
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        cookies = {"ic_access": token} if token else {}
        return await client.get(DIAGNOSTICS_PATH, cookies=cookies)


@pytest.mark.asyncio
async def test_diagnostics_requires_admin(admin_env, clean_users_table):
    assert (await _get_diagnostics()).status_code == 401
    token = await _make_user_token(f"nonadmin-{uuid.uuid4()}@example.com")
    assert (await _get_diagnostics(token=token)).status_code == 403


@pytest.mark.asyncio
async def test_admin_diagnostics_redacts_secrets(admin_env, clean_users_table, monkeypatch):
    settings = get_settings()
    secrets = {
        "database_url": "postgresql+asyncpg://diag:supersecret-pg@db:5432/diagdb",
        "mongo_url": "mongodb://diag:hunter2-mongo@mongo:27017",
        "nats_url": "nats://diag:hunter2-nats@nats:4222",
        "litellm_master_key": "sk-diag-super-secret",
        "jwt_secret": "jwt-diag-super-secret-0123456789",
        "session_secret": "session-diag-super-secret-0123456789",
        "s3_access_key": "AKIADIAGSECRET",
        "s3_secret_key": "s3-diag-super-secret",
        "google_client_secret": "google-diag-super-secret",
    }
    for key, value in secrets.items():
        monkeypatch.setattr(settings, key, value)

    token = await _make_user_token("diag-admin@example.com")
    resp = await _get_diagnostics(token=token)

    assert resp.status_code == 200
    body = resp.json()
    for key in ("version", "app_env", "migration_head", "readiness", "features", "dependencies"):
        assert key in body
    raw = resp.text
    for value in secrets.values():
        assert value not in raw
    for marker in ("hunter2", "supersecret", "sk-diag", "AKIADIAG", "postgresql://", "mongodb://"):
        assert marker not in raw

    assert isinstance(body["readiness"], dict)
    assert isinstance(body["features"], dict)
    assert isinstance(body["dependencies"], dict)
    assert all(isinstance(v, bool) for v in body["features"].values())
    assert all(isinstance(v, str) for v in body["readiness"].values())
    assert all(isinstance(v, str) for v in body["dependencies"].values())
    assert body["migration_head"]
