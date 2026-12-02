"""Shared helpers for the LLM-access API tests (real backend, real DB)."""

import uuid

import httpx
import pytest
from sqlalchemy import delete

from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.provider_credential import ProviderCredentialRow
from app.models.user import User
from app.providers import ProviderCredential, upsert_credential
from app.security.tokens import mint_access_token

ADMIN_EMAIL = "llm-admin@example.com"


@pytest.fixture(autouse=True)
async def _clean_llm_tables(clean_users_table):
    yield
    async with SessionFactory() as db:
        for model in (LlmModelOrderRow, AppSettingRow, ProviderCredentialRow):
            await db.execute(delete(model))
        await db.commit()


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_emails", ADMIN_EMAIL)


async def make_user(*, email: str | None = None, paid: bool = False) -> User:
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}",
            email=email or f"api-{uuid.uuid4()}@example.com",
            is_paid=paid,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user


async def save_key(provider: str, key: str, user_id=None, **extra) -> None:
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            credential=ProviderCredential(provider=provider, api_key=key, **extra),
            user_id=user_id,
        )


async def call(method: str, path: str, user: User | None = None, *, versioned=False, **kwargs):
    """One request. ``versioned`` uses a lifecycle token, which requires the CSRF echo."""
    from app.db.mongo import get_mongo_db

    app = create_app()
    app.state.mongo_db = get_mongo_db()
    cookies = {}
    if user is not None:
        token = (
            mint_access_token(str(user.id), user.token_version)
            if versioned
            else create_access_token(str(user.id))
        )
        cookies["ic_access"] = token
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test", cookies=cookies
    ) as client:
        return await client.request(method, f"/api/v1{path}", **kwargs)
