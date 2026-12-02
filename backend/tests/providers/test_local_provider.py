"""Local / OpenAI-compatible provider: base URL instead of an API key."""

import pytest
from pydantic import ValidationError

from app.db.sqlalchemy import SessionFactory
from app.providers import (
    ProviderCredential,
    ProviderId,
    get_credential,
    get_provider,
    load_base_url,
    load_secret,
    upsert_credential,
)


def test_local_credential_requires_base_url_not_key():
    cred = ProviderCredential(provider="local", base_url="http://host.docker.internal:11434/v1")
    assert cred.api_key is None
    with pytest.raises(ValidationError):
        ProviderCredential(provider="local")
    with pytest.raises(ValidationError):
        ProviderCredential(provider="gemini", base_url="http://x")  # key required for non-local
    with pytest.raises(ValidationError):
        ProviderCredential(provider="local", base_url="ftp://nope")
    with pytest.raises(ValidationError):
        ProviderCredential(provider="local", base_url="   ")


def test_local_credential_may_carry_optional_key_and_repr_redacts():
    cred = ProviderCredential(provider="local", base_url="http://h:1/v1", api_key="secret-token")
    assert cred.api_key == "secret-token"
    assert "secret-token" not in repr(cred)


def test_local_catalog_entry():
    meta = get_provider(ProviderId.LOCAL)
    assert meta.display_name == "Local / OpenAI-compatible"
    assert meta.default_alias == "local/llama3.1:8b"
    assert meta.key_prefixes == ()
    assert meta.docs_url == "https://ollama.com"


async def test_local_round_trip():
    async with SessionFactory() as db:
        masked = await upsert_credential(
            db, credential=ProviderCredential(provider="local", base_url="http://h:11434/v1")
        )
        assert masked.base_url == "http://h:11434/v1"
        assert await load_base_url(db, user_id=None, provider="local") == "http://h:11434/v1"
        assert await load_secret(db, user_id=None, provider="local") is None
        fetched = await get_credential(db, user_id=None, provider=ProviderId.LOCAL)
        assert fetched is not None and fetched.base_url == "http://h:11434/v1"


async def test_local_upsert_replaces_base_url_and_clears_key():
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            credential=ProviderCredential(provider="local", base_url="http://a/v1", api_key="tok"),
        )
        assert await load_secret(db, user_id=None, provider="local") == "tok"
        await upsert_credential(
            db, credential=ProviderCredential(provider="local", base_url="http://b/v1")
        )
        assert await load_base_url(db, user_id=None, provider="local") == "http://b/v1"
        assert await load_secret(db, user_id=None, provider="local") is None


async def test_load_base_url_none_for_keyed_provider_and_missing():
    async with SessionFactory() as db:
        assert await load_base_url(db, user_id=None, provider="local") is None
        await upsert_credential(
            db, credential=ProviderCredential(provider="groq", api_key="gsk_1234567890abcd")
        )
        assert await load_base_url(db, user_id=None, provider="groq") is None
