"""P3: gateway injection — per-request api_key only for the matched provider."""

import json
from dataclasses import dataclass
from uuid import uuid4

import httpx
import pytest
from mongomock_motor import AsyncMongoMockClient

from app import providers_gateway as pg
from app.gateway import llm as llm_mod
from app.gateway.llm import LLMGatewayError, chat_completion, clear_model_cooldowns

BYOK_KEY = "sk-test-BYOK-SUPERSECRET-DO-NOT-LOG"


@dataclass(frozen=True)
class FakeCredential:
    provider: str
    api_key: str
    source: str
    enabled: bool = True
    model_alias: str | None = None


class RecordingLog:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def info(self, event: str, **kwargs) -> None:
        self.calls.append((event, kwargs))

    def warning(self, event: str, **kwargs) -> None:
        self.calls.append((event, kwargs))

    def error(self, event: str, **kwargs) -> None:
        self.calls.append((event, kwargs))

    @property
    def rendered(self) -> str:
        return repr(self.calls)


def _async_store(user=None, glob=None):
    async def _lookup(provider, user_id):
        return user, glob

    return _lookup


@pytest.fixture(autouse=True)
def _cooldowns():
    clear_model_cooldowns()
    yield
    clear_model_cooldowns()


@pytest.fixture(autouse=True)
def _no_store(monkeypatch):
    """Default: no DB credential, so env-backed traffic is byte-for-byte unchanged."""

    async def _empty(provider, user_id):
        return None, None

    monkeypatch.setattr(pg, "_lookup_store", _empty)


def _success(content: str = "Hello!") -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "choices": [{"message": {"role": "assistant", "content": content}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 2, "total_tokens": 7},
        },
    )


@pytest.mark.asyncio
async def test_env_backed_call_has_no_api_key_body_field_and_keeps_fallback():
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append(body)
        assert request.headers["Authorization"].startswith("Bearer ")
        if body["model"] == "interview-chat":
            return httpx.Response(503, json={"error": "quota"})
        return _success()

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        content = await chat_completion(
            client,
            model="interview-chat",
            messages=[{"role": "user", "content": "hi"}],
            max_attempts=1,
        )

    assert content == "Hello!"
    assert [body["model"] for body in seen] == ["interview-chat", "interview-chat-gemini"]
    assert all("api_key" not in body for body in seen)


@pytest.mark.asyncio
async def test_byok_injects_api_key_only_on_matched_provider_alias(monkeypatch):
    seen: list[dict] = []
    user = FakeCredential("groq", BYOK_KEY, "user", model_alias="interview-chat-groq-byok")
    monkeypatch.setattr(pg, "_lookup_store", _async_store(user=user))

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen.append(body)
        assert request.headers["Authorization"].startswith("Bearer ")
        return httpx.Response(503, json={"error": "quota"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(LLMGatewayError):
            await chat_completion(
                client,
                model="interview-chat",
                messages=[{"role": "user", "content": "hi"}],
                user_id=uuid4(),
                max_attempts=1,
            )

    # One deployment only: no cross-provider Gemini fallback with a Groq key.
    assert [body["model"] for body in seen] == ["interview-chat-groq-byok"]
    assert seen[0]["api_key"] == BYOK_KEY


@pytest.mark.asyncio
async def test_byok_key_is_not_written_to_mongo_log_or_gateway_logs(monkeypatch):
    user = FakeCredential("groq", BYOK_KEY, "user", model_alias="interview-chat-groq-byok")
    monkeypatch.setattr(pg, "_lookup_store", _async_store(user=user))
    gateway_log = RecordingLog()
    resolution_log = RecordingLog()
    monkeypatch.setattr(llm_mod, "log", gateway_log)
    monkeypatch.setattr(pg, "log", resolution_log)
    mongo_db = AsyncMongoMockClient()["testdb"]

    def handler(request: httpx.Request) -> httpx.Response:
        return _success()

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await chat_completion(
            client,
            model="interview-chat",
            messages=[{"role": "user", "content": "hi"}],
            mongo_db=mongo_db,
            user_id=uuid4(),
        )

    logged = await mongo_db.llm_call_logs.find_one({})
    assert logged is not None
    assert BYOK_KEY not in repr(logged)
    assert BYOK_KEY not in gateway_log.rendered
    assert BYOK_KEY not in resolution_log.rendered
    assert any(
        event == "credential_resolved" and kw.get("credential_source") == "user"
        for event, kw in resolution_log.calls
    )


@pytest.mark.asyncio
async def test_global_key_also_rewrites_to_provider_scoped_alias(monkeypatch):
    glob = FakeCredential("gemini", BYOK_KEY, "global", model_alias="interview-chat-gemini-byok")
    monkeypatch.setattr(pg, "_lookup_store", _async_store(glob=glob))
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(503, json={"error": "quota"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(LLMGatewayError):
            await chat_completion(
                client,
                model="interview-chat-gemini",
                messages=[{"role": "user", "content": "hi"}],
                max_attempts=1,
            )

    assert [body["model"] for body in seen] == ["interview-chat-gemini-byok"]
    assert seen[0]["api_key"] == BYOK_KEY
