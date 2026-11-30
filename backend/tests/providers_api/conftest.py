"""Shared fixtures for the provider/BYOK API tests.

The routes depend on ``app.api.v1.providers.get_provider_backend`` which lazily
imports the public ``app.providers`` module. Tests override that single
dependency with the in-memory ``FakeBackend`` below so the API layer can be
tested before (and independently of) the P1 store/crypto module landing. The
fake mirrors P1's committed public signatures exactly (commit 4b18096).
"""

import uuid
from dataclasses import dataclass
from enum import StrEnum
from types import SimpleNamespace

import httpx
import pytest

from app.api.v1 import providers as providers_api
from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.user import User

PLAINTEXT_KEY = "gsk_PLAINTEXTSECRET9876"
ADMIN_EMAIL = "p2-admin@example.com"


class FakeProviderId(StrEnum):
    GROQ = "groq"
    GEMINI = "gemini"
    OPENROUTER = "openrouter"
    NIM = "nim"


@dataclass(frozen=True)
class FakeProviderMeta:
    id: FakeProviderId
    key_prefixes: tuple[str, ...]


@dataclass
class FakeProviderCredential:
    provider: FakeProviderId
    api_key: str
    model_alias: str | None = None
    enabled: bool = True


class FakeMaskedCredential:
    """Mirrors the public MaskedCredential shape used by the routes."""

    def __init__(self, provider, key_hint, model_alias=None, enabled=True):
        self.provider = provider
        self.key_hint = key_hint
        self.model_alias = model_alias
        self.enabled = enabled
        self.created_at = "2026-11-30T00:00:00Z"
        self.updated_at = "2026-11-30T00:00:00Z"


_PREFIXES = {
    FakeProviderId.GROQ: ("gsk_",),
    FakeProviderId.GEMINI: ("AIza",),
    FakeProviderId.OPENROUTER: ("sk-or-v1-",),
    FakeProviderId.NIM: ("nvapi-",),
}


class FakeBackend:
    """In-memory stand-in for the public ``app.providers`` module."""

    ProviderId = FakeProviderId
    ProviderCredential = FakeProviderCredential

    @staticmethod
    def get_provider(provider) -> FakeProviderMeta:
        try:
            pid = FakeProviderId(provider)
        except ValueError as exc:
            raise KeyError(f"unknown provider: {provider!r}") from exc
        return FakeProviderMeta(pid, _PREFIXES[pid])

    def __init__(self):
        self.global_creds: dict[str, FakeMaskedCredential] = {}
        self.user_creds: dict[tuple[str, str], FakeMaskedCredential] = {}
        self.secrets: dict[tuple[str | None, str], str] = {}

    @staticmethod
    def _hint(key: str) -> str:
        # P1's crypto.key_hint stores exactly the last four characters.
        return key[-4:]

    @staticmethod
    def _scope(user_id) -> str | None:
        return None if user_id is None else str(user_id)

    def seed_global(self, provider, key):
        self.global_creds[provider] = FakeMaskedCredential(provider, self._hint(key))
        self.secrets[(None, provider)] = key

    def seed_user(self, user_id, provider, key):
        self.user_creds[(str(user_id), provider)] = FakeMaskedCredential(
            provider, self._hint(key)
        )
        self.secrets[(str(user_id), provider)] = key

    async def upsert_credential(self, db, *, credential, user_id=None):
        scope = self._scope(user_id)
        provider = credential.provider.value
        masked = FakeMaskedCredential(
            provider,
            self._hint(credential.api_key),
            credential.model_alias,
            credential.enabled,
        )
        if scope is None:
            self.global_creds[provider] = masked
        else:
            self.user_creds[(scope, provider)] = masked
        self.secrets[(scope, provider)] = credential.api_key
        return masked

    async def get_credential(self, db, *, user_id, provider):
        scope = self._scope(user_id)
        if scope is None:
            return self.global_creds.get(provider.value)
        return self.user_creds.get((scope, provider.value))

    async def list_credentials(self, db, *, user_id):
        scope = self._scope(user_id)
        if scope is None:
            return list(self.global_creds.values())
        return [c for (uid, _p), c in self.user_creds.items() if uid == scope]

    async def delete_credential(self, db, *, user_id, provider):
        scope = self._scope(user_id)
        key = provider.value
        if scope is None:
            existed = self.global_creds.pop(key, None) is not None
        else:
            existed = self.user_creds.pop((scope, key), None) is not None
        self.secrets.pop((scope, key), None)
        return existed

    async def load_secret(self, db, *, user_id, provider):
        return self.secrets.get((self._scope(user_id), provider.value))


class FakeProbe:
    """Deterministic stand-in for the short-timeout connection check."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []

    async def __call__(self, *, provider, api_key):
        self.calls.append((provider, api_key))
        if api_key.endswith("badtext"):
            # Deliberately leaks provider text; the route must sanitize it.
            return SimpleNamespace(
                ok=False, error_label="OperationError: provider said secret42"
            )
        if api_key.endswith("failed"):
            return SimpleNamespace(ok=False, error_label=None)
        return SimpleNamespace(ok=True, error_label=None)


class SpyLogger:
    """Deterministic log capture (avoids structlog's cached-logger pitfall)."""

    def __init__(self):
        self.events: list[tuple[str, dict]] = []

    def _record(self, event, kwargs):
        self.events.append((event, kwargs))

    def info(self, event, **kwargs):
        self._record(event, kwargs)

    def warning(self, event, **kwargs):
        self._record(event, kwargs)

    def error(self, event, **kwargs):
        self._record(event, kwargs)

    def bind(self, **kwargs):
        return self

    def __repr__(self):
        return f"SpyLogger(events={self.events!r})"


@pytest.fixture
def fake_backend():
    return FakeBackend()


@pytest.fixture
def fake_probe():
    return FakeProbe()


@pytest.fixture
def log_spy(monkeypatch):
    spy = SpyLogger()
    monkeypatch.setattr(providers_api, "log", spy)
    return spy


@pytest.fixture
def admin_env(monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_emails", ADMIN_EMAIL)


@pytest.fixture
def make_client(fake_backend, fake_probe):
    """Return an async-client factory with backend + probe overridden."""

    def _make(backend=None, probe=None):
        app = create_app()
        app.dependency_overrides[providers_api.get_provider_backend] = (
            lambda: backend or fake_backend
        )
        app.dependency_overrides[providers_api.get_connection_probe] = (
            lambda: probe or fake_probe
        )
        return httpx.ASGITransport(app=app)

    return _make


async def make_user(email: str) -> tuple[User, str]:
    async with SessionFactory() as session:
        user = User(google_sub=f"p2-sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user, create_access_token(str(user.id))


async def client_request(transport, method, path, **kwargs):
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)
