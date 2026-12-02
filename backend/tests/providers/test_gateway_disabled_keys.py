"""Disabled-key handling in providers_gateway.apply_credential.

Docstring precedence: **enabled** user key -> **enabled** global key -> env.
A disabled credential is never selected; its plaintext secret is never read;
it simply falls through to the next scope. Verified against the landed store
(real test DB) and against synthetic scopes. Public API is unchanged.
"""

import uuid
from uuid import uuid4

import pytest

from app import providers_gateway as pg
from app.db.sqlalchemy import SessionFactory
from app.models.user import User
from app.providers import ProviderCredential, ProviderId, upsert_credential

USER_KEY = "sk-test-USER-SUPERSECRET-DO-NOT-LOG"
GLOBAL_KEY = "sk-test-GLOBAL-SUPERSECRET-DO-NOT-LOG"


async def _make_user(email: str) -> uuid.UUID:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{email}", email=email, name="Disabled Key Test")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


def test_docstring_states_enabled_precedence():
    doc = pg.apply_credential.__doc__ or ""
    assert "enabled user key" in doc
    assert "enabled global key" in doc
    assert "env" in doc


@pytest.mark.asyncio
async def test_disabled_user_key_falls_through_to_enabled_global(monkeypatch):
    async def _store(provider, user_id):
        return (
            pg.CredentialOverride("groq", "", "user", enabled=False),
            pg.CredentialOverride("groq", GLOBAL_KEY, "global", enabled=True),
        )

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "global"
    assert result.api_key == GLOBAL_KEY
    # disabled user key material never surfaces
    assert USER_KEY not in repr(result)


@pytest.mark.asyncio
async def test_disabled_user_key_without_global_falls_through_to_env(monkeypatch):
    async def _store(provider, user_id):
        return (pg.CredentialOverride("groq", "", "user", enabled=False), None)

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None
    assert result.model == "interview-chat"


@pytest.mark.asyncio
async def test_disabled_global_key_falls_through_to_env(monkeypatch):
    async def _store(provider, user_id):
        return (None, pg.CredentialOverride("groq", "", "global", enabled=False))

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None


@pytest.mark.asyncio
async def test_disabled_user_key_over_enabled_global_with_real_store():
    """Real store: disabled user row must not shadow an enabled global row,
    and its plaintext secret must not be decrypted/selected."""
    user_id = await _make_user("disabled@example.com")
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            user_id=user_id,
            credential=ProviderCredential(
                provider=ProviderId.GROQ, api_key=USER_KEY, enabled=False
            ),
        )
        await upsert_credential(
            db,
            user_id=None,
            credential=ProviderCredential(
                provider=ProviderId.GROQ, api_key=GLOBAL_KEY, enabled=True
            ),
        )

    # _lookup_store exposes the disabled user scope WITHOUT decrypting it...
    user_scope, global_scope = await pg._lookup_store("groq", user_id)
    assert user_scope is not None and user_scope.enabled is False
    assert user_scope.api_key == ""  # secret not loaded for disabled rows
    assert global_scope is not None and global_scope.enabled is True
    assert global_scope.api_key == GLOBAL_KEY

    # ...and resolution falls through to the enabled global key.
    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=user_id)
    assert result.credential_source == "global"
    assert result.api_key == GLOBAL_KEY
    assert USER_KEY not in repr(result)


@pytest.mark.asyncio
async def test_disabled_global_key_over_real_store_falls_through_to_env():
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            user_id=None,
            credential=ProviderCredential(
                provider=ProviderId.GROQ, api_key=GLOBAL_KEY, enabled=False
            ),
        )

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=None)
    assert result.credential_source == "env"
    assert result.api_key is None
    assert GLOBAL_KEY not in repr(result)
