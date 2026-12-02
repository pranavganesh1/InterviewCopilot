"""P3: BYOK resolution precedence and provider-aware fallback scoping.

No real keys: the sentinel below is a fake test value. Tests assert it never
appears in log records — plaintext credentials must never be logged.
"""

from dataclasses import dataclass
from uuid import uuid4

import pytest

from app import providers_gateway as pg

USER_KEY = "sk-test-USER-SUPERSECRET-DO-NOT-LOG"
GLOBAL_KEY = "sk-test-GLOBAL-SUPERSECRET-DO-NOT-LOG"


class RecordingLog:
    """Captures structlog calls without touching the real logging pipeline."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def _record(self, level: str, event: str, **kwargs) -> None:
        self.calls.append((event, kwargs))

    def info(self, event: str, **kwargs) -> None:
        self._record("info", event, **kwargs)

    def warning(self, event: str, **kwargs) -> None:
        self._record("warning", event, **kwargs)

    def error(self, event: str, **kwargs) -> None:
        self._record("error", event, **kwargs)

    @property
    def rendered(self) -> str:
        return repr(self.calls)


@dataclass(frozen=True)
class FakeCredential:
    provider: str
    api_key: str
    source: str
    enabled: bool = True
    model_alias: str | None = None


@pytest.fixture
def no_store(monkeypatch):
    async def _empty(provider, user_id):
        return None, None

    monkeypatch.setattr(pg, "_lookup_store", _empty)


@pytest.fixture
def recorder(monkeypatch):
    log = RecordingLog()
    monkeypatch.setattr(pg, "log", log)
    return log


def test_result_objects_redact_keys_in_repr():
    override = pg.CredentialOverride("groq", USER_KEY, "user")
    resolution = pg.GatewayResolution("interview-chat", GLOBAL_KEY, "global", "groq", ())
    assert USER_KEY not in repr(override) and "***" in repr(override)
    assert GLOBAL_KEY not in repr(resolution) and "***" in repr(resolution)


def test_provider_for_model_maps_aliases_and_raw_model_names():
    assert pg.provider_for_model("interview-chat") == "groq"
    assert pg.provider_for_model("structured-json") == "groq"
    assert pg.provider_for_model("interview-chat-gemini") == "gemini"
    assert pg.provider_for_model("structured-json-gemini") == "gemini"
    assert pg.provider_for_model("interview-chat-openrouter") == "openrouter"
    assert pg.provider_for_model("interview-chat-nim") == "nim"
    # P1 ProviderId.NIM is "nim"; both raw prefixes must land on it.
    assert pg.provider_for_model("nim/meta/llama3-8b-instruct") == "nim"
    assert pg.provider_for_model("openrouter/meta-llama/llama-3.3-70b-instruct") == "openrouter"
    assert pg.provider_for_model("gemini/gemini-2.5-flash") == "gemini"
    assert pg.provider_for_model("groq/llama-3.3-70b-versatile") == "groq"
    assert pg.provider_for_model("mystery-model") is None


def test_scope_chain_keeps_only_same_provider_candidates():
    mixed = ["interview-chat", "interview-chat-gemini", "interview-chat-openrouter"]
    kept, suppressed = pg.scope_chain_to_provider(mixed, "groq")
    assert kept == ["interview-chat"]
    assert suppressed == ["interview-chat-gemini", "interview-chat-openrouter"]

    kept_gemini, _ = pg.scope_chain_to_provider(mixed, "gemini")
    assert kept_gemini == ["interview-chat-gemini"]


@pytest.mark.asyncio
async def test_user_key_wins_over_global(monkeypatch, recorder):
    user = FakeCredential("groq", USER_KEY, "user", model_alias="interview-chat-groq-byok")
    glob = FakeCredential("groq", GLOBAL_KEY, "global")

    async def _store(provider, user_id):
        return user, glob

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential(
        "interview-chat",
        ["interview-chat", "interview-chat", "interview-chat-gemini"],
        user_id=uuid4(),
    )

    assert result.credential_source == "user"
    assert result.api_key == USER_KEY
    assert result.provider == "groq"
    assert result.model == "interview-chat-groq-byok"
    # Cross-provider Gemini fallback must never be in a BYOK chain.
    assert result.chain == ("interview-chat-groq-byok",)
    assert any(event == "credential_resolved" for event, _ in recorder.calls)
    assert all(kw.get("credential_source") in ("user", "global", "env") for _, kw in recorder.calls)
    assert USER_KEY not in recorder.rendered
    assert GLOBAL_KEY not in recorder.rendered


@pytest.mark.asyncio
async def test_disabled_user_key_falls_through_to_global(monkeypatch, recorder):
    disabled_user = FakeCredential("groq", USER_KEY, "user", enabled=False)
    glob = FakeCredential("groq", GLOBAL_KEY, "global")

    async def _store(provider, user_id):
        return disabled_user, glob

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "global"
    assert result.api_key == GLOBAL_KEY
    assert any(
        event == "provider_fallback" and kw.get("reason") == "disabled_user_key"
        for event, kw in recorder.calls
    )
    assert USER_KEY not in recorder.rendered


@pytest.mark.asyncio
async def test_env_fallback_when_no_stored_key(no_store, recorder):
    chain = ["interview-chat", "interview-chat-gemini"]
    result = await pg.apply_credential("interview-chat", chain, user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None  # no per-request override: env config unchanged
    assert result.model == "interview-chat"
    assert result.chain == tuple(chain)  # existing mixed-provider chain preserved
    assert result.suppressed_fallbacks == ()
    assert any(
        event == "credential_resolved" and kw.get("credential_source") == "env"
        for event, kw in recorder.calls
    )


@pytest.mark.asyncio
async def test_store_error_falls_back_to_env_with_class_name_only(monkeypatch, recorder):
    async def explode(provider, user_id):
        raise RuntimeError(f"db broken with {USER_KEY}")

    monkeypatch.setattr(pg, "_lookup_store", explode)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None
    assert any(
        event == "store_lookup_failed" and kw.get("error_class") == "RuntimeError"
        for event, kw in recorder.calls
    )
    assert USER_KEY not in recorder.rendered


@pytest.mark.asyncio
async def test_disabled_global_key_falls_through_to_env(monkeypatch, recorder):
    disabled = FakeCredential("groq", GLOBAL_KEY, "global", enabled=False)

    async def _store(provider, user_id):
        return None, disabled

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None
    assert any(
        event == "provider_fallback" and kw.get("reason") == "disabled_global_key"
        for event, kw in recorder.calls
    )
    assert GLOBAL_KEY not in recorder.rendered


@pytest.mark.asyncio
async def test_feature_flag_off_keeps_env_behavior(monkeypatch, recorder):
    monkeypatch.setattr(pg, "_credentials_enabled", lambda: False)

    async def _forbidden(provider, user_id):
        pytest.fail("store must not be read when flag is off")

    monkeypatch.setattr(pg, "_lookup_store", _forbidden)

    result = await pg.apply_credential("interview-chat", ["interview-chat"], user_id=uuid4())

    assert result.credential_source == "env"
    assert result.api_key is None


@pytest.mark.asyncio
async def test_model_alias_from_different_provider_is_ignored(monkeypatch, recorder):
    """A stale OpenRouter alias on a Groq key must not send the key to OpenRouter."""
    user = FakeCredential("groq", USER_KEY, "user", model_alias="interview-chat-openrouter")

    async def _store(provider, user_id):
        return user, None

    monkeypatch.setattr(pg, "_lookup_store", _store)

    result = await pg.apply_credential(
        "interview-chat", ["interview-chat", "interview-chat-gemini"], user_id=uuid4()
    )

    assert result.model == "interview-chat-groq-byok"
    assert result.chain == ("interview-chat-groq-byok",)
    assert any(event == "credential_alias_provider_mismatch" for event, _ in recorder.calls)


@pytest.mark.asyncio
async def test_read_public_api_uses_landed_async_store_contract():
    """Adapter must work with app.providers' async get_credential/load_secret API."""
    user_id = uuid4()

    class FakeProvidersApi:
        @staticmethod
        async def get_credential(db, *, user_id, provider):
            assert provider.value == "groq"
            if user_id is None:
                return FakeCredential("groq", "", "global", model_alias="interview-chat-groq-byok")
            return FakeCredential("groq", "", "user")

        @staticmethod
        async def load_secret(db, *, user_id, provider):
            return USER_KEY if user_id is not None else GLOBAL_KEY

        class ProviderId:
            def __new__(cls, value):
                obj = object.__new__(cls)
                obj.value = value
                return obj

    user, glob = await pg._read_public_api(FakeProvidersApi, object(), "groq", user_id)

    assert user is not None and user.api_key == USER_KEY and user.source == "user"
    assert glob is not None and glob.api_key == GLOBAL_KEY and glob.source == "global"
    assert glob.model_alias == "interview-chat-groq-byok"


@pytest.mark.asyncio
async def test_lookup_store_opens_session_and_calls_public_api(monkeypatch):
    """End-to-end wiring check: async session + landed get_credential/load_secret."""
    calls: list[tuple] = []

    class FakeProvidersApi:
        class ProviderId:
            def __new__(cls, value):
                obj = object.__new__(cls)
                obj.value = value
                return obj

        @staticmethod
        async def get_credential(db, *, user_id, provider):
            calls.append(("get_credential", user_id, provider.value))
            return FakeCredential("groq", "", "user" if user_id else "global")

        @staticmethod
        async def load_secret(db, *, user_id, provider):
            calls.append(("load_secret", user_id, provider.value))
            return USER_KEY if user_id else GLOBAL_KEY

    class FakeSessionFactory:
        def __call__(self):
            return self

        async def __aenter__(self):
            return object()

        async def __aexit__(self, *_args):
            return False

    monkeypatch.setattr(pg, "_public_api", lambda: FakeProvidersApi)
    monkeypatch.setattr("app.db.sqlalchemy.SessionFactory", FakeSessionFactory(), raising=False)

    user_id = uuid4()
    user, glob = await pg._lookup_store("groq", user_id)

    assert user is not None and user.api_key == USER_KEY and user.source == "user"
    assert glob is not None and glob.api_key == GLOBAL_KEY and glob.source == "global"
    assert calls == [
        ("get_credential", user_id, "groq"),
        ("load_secret", user_id, "groq"),
        ("get_credential", None, "groq"),
        ("load_secret", None, "groq"),
    ]


@pytest.mark.asyncio
async def test_read_public_api_skips_disabled_scope_without_decrypting(monkeypatch):
    class FakeProvidersApi:
        @staticmethod
        async def get_credential(db, *, user_id, provider):
            if user_id is None:
                return None
            return FakeCredential("groq", "", "user", enabled=False)

        @staticmethod
        async def load_secret(db, *, user_id, provider):
            pytest.fail("disabled credential must not be decrypted")

    user, glob = await pg._read_public_api(FakeProvidersApi, object(), "groq", uuid4())

    assert user is not None and user.enabled is False and user.api_key == ""
    assert glob is None
