"""The gateway runs every call on the caller's resolved model order."""

import json
from uuid import uuid4

import httpx
import pytest
from pydantic import BaseModel

from app.gateway import llm as gateway_llm
from app.gateway.llm import LLMCause, LLMGatewayError, chat_completion, clear_model_cooldowns
from app.gateway.structured import structured_completion
from app.llm_access import SYSTEM, LlmNotConfigured, ResolvedEntry


@pytest.fixture(autouse=True)
def _live(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "live")
    clear_model_cooldowns()
    yield
    clear_model_cooldowns()


def _entry(provider: str, model: str, *, key: str | None = None, source="user", base=None):
    route = f"openai/{model}" if provider == "local" else f"{provider}/{model}"
    return ResolvedEntry(
        provider=provider, litellm_model=route, api_key=key, api_base=base, source=source
    )


def _patch_chain(monkeypatch, entries, seen=None):
    async def fake(user_id, *, purpose="default"):
        if seen is not None:
            seen.append((user_id, purpose))
        if isinstance(entries, Exception):
            raise entries
        return list(entries)

    monkeypatch.setattr(gateway_llm, "resolve_chain", fake)
    # structured_completion resolves through its own import of the same function.
    monkeypatch.setattr("app.gateway.structured.resolve_chain", fake)


def _patch_chat_once(monkeypatch, behaviours: dict):
    """behaviours: litellm_model -> content str or LLMGatewayError; records the call kwargs."""
    calls: list[dict] = []

    async def fake(client, **kwargs):
        calls.append(kwargs)
        outcome = behaviours[kwargs["model"]]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(gateway_llm, "_chat_once", fake)
    return calls


MESSAGES = [{"role": "user", "content": "hi"}]


async def _chat(**kwargs):
    kwargs.setdefault("user_id", SYSTEM)
    async with httpx.AsyncClient() as client:
        return await chat_completion(
            client,
            model="interview-chat",
            messages=MESSAGES,
            max_attempts=1,
            **kwargs,
        )


async def test_sends_each_entry_key_in_order(monkeypatch):
    _patch_chain(
        monkeypatch,
        [_entry("gemini", "g1", key="K-GEM"), _entry("groq", "r1", key="K-GROQ")],
    )
    calls = _patch_chat_once(
        monkeypatch,
        {
            "gemini/g1": LLMGatewayError("down", cause=LLMCause.overloaded, status_code=503),
            "groq/r1": "answer",
        },
    )
    assert await _chat() == "answer"
    assert [(c["model"], c["api_key"]) for c in calls] == [
        ("gemini/g1", "K-GEM"),
        ("groq/r1", "K-GROQ"),
    ]
    assert gateway_llm.llm_model_used.get() == "groq/r1"


async def test_chain_continues_after_auth_failure(monkeypatch):
    _patch_chain(
        monkeypatch,
        [_entry("gemini", "g1", key="BAD"), _entry("groq", "r1", key="ADMIN", source="admin")],
    )
    calls = _patch_chat_once(
        monkeypatch,
        {
            "gemini/g1": LLMGatewayError("401", cause=LLMCause.auth_failed, status_code=401),
            "groq/r1": "ok",
        },
    )
    assert await _chat() == "ok"
    assert [c["api_key"] for c in calls] == ["BAD", "ADMIN"]


async def test_local_entry_sends_api_base_and_no_key(monkeypatch):
    _patch_chain(monkeypatch, [_entry("local", "llama3.1:8b", base="http://h:11434/v1")])
    sent: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "hello"}}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await chat_completion(
            client, model="interview-chat", user_id=SYSTEM, messages=MESSAGES, max_attempts=1
        )
    assert out == "hello"
    assert sent["model"] == "openai/llama3.1:8b"
    assert sent["api_base"] == "http://h:11434/v1"
    # A keyless local server still needs a placeholder: LiteLLM's client refuses none.
    assert sent["api_key"] == gateway_llm.KEYLESS_PLACEHOLDER


async def test_cloud_entry_payload_has_key_and_no_api_base(monkeypatch):
    _patch_chain(monkeypatch, [_entry("groq", "r1", key="SECRET")])
    sent: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        sent.update(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "x"}}]})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await chat_completion(
            client, model="interview-chat", user_id=SYSTEM, messages=MESSAGES, max_attempts=1
        )
    assert sent["api_key"] == "SECRET"
    assert "api_base" not in sent


async def test_no_entries_raises_llm_not_configured(monkeypatch):
    _patch_chain(monkeypatch, LlmNotConfigured())
    with pytest.raises(LlmNotConfigured) as exc:
        await _chat()
    assert exc.value.code == "llm_not_configured"
    assert exc.value.status_code == 409


async def test_start_index_skips_earlier_entries(monkeypatch):
    _patch_chain(
        monkeypatch,
        [_entry("gemini", "g1", key="A"), _entry("groq", "r1", key="B")],
    )
    calls = _patch_chat_once(monkeypatch, {"gemini/g1": "first", "groq/r1": "second"})
    assert await _chat(start_index=1) == "second"
    assert [c["model"] for c in calls] == ["groq/r1"]
    # An index past the end stays on the last entry.
    calls.clear()
    assert await _chat(start_index=9) == "second"
    assert [c["model"] for c in calls] == ["groq/r1"]


async def test_purpose_and_user_forwarded_to_resolver(monkeypatch):
    seen: list = []
    _patch_chain(monkeypatch, [_entry("groq", "r1", key="B")], seen)
    _patch_chat_once(monkeypatch, {"groq/r1": "ok"})
    uid = uuid4()
    await _chat(user_id=uid, purpose="onboarding")
    assert seen == [(uid, "onboarding")]


async def test_mock_mode_skips_resolution(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    _patch_chain(monkeypatch, AssertionError("resolve_chain must not run in mock mode"))
    out = await _chat()
    assert isinstance(out, str)


async def test_cooldown_is_scoped_to_the_key(monkeypatch):
    """A user's own rate-limited key must not cool the model for admin-key traffic."""
    user_entry = _entry("groq", "r1", key="USER-KEY", source="user")
    admin_entry = _entry("groq", "r1", key="ADMIN-KEY", source="admin")
    _patch_chain(monkeypatch, [user_entry])
    _patch_chat_once(
        monkeypatch,
        {"groq/r1": LLMGatewayError("429", cause=LLMCause.rate_limited, status_code=429)},
    )
    with pytest.raises(LLMGatewayError):
        await _chat()
    _patch_chain(monkeypatch, [admin_entry])
    calls = _patch_chat_once(monkeypatch, {"groq/r1": "fine"})
    assert await _chat() == "fine"
    assert len(calls) == 1


async def test_budget_degrade_keeps_last_entry_only_for_admin_key_spend(monkeypatch):
    entries = [
        _entry("gemini", "g1", key="A", source="admin"),
        _entry("groq", "r1", key="B", source="admin"),
    ]
    uid = uuid4()
    _patch_chain(monkeypatch, entries)

    class Access:
        is_admin = False

    async def access(_uid):
        return Access()

    async def state(_uid, _mongo=None):
        return "degrade"

    monkeypatch.setattr(gateway_llm, "get_access", access)
    monkeypatch.setattr("app.llm.budget.budget_state", state)
    calls = _patch_chat_once(monkeypatch, {"gemini/g1": "first", "groq/r1": "last"})
    assert await _chat(user_id=uid) == "last"
    assert [c["model"] for c in calls] == ["groq/r1"]

    # Own-key spend is never budgeted.
    own = [_entry("gemini", "g1", key="A"), _entry("groq", "r1", key="B")]
    _patch_chain(monkeypatch, own)
    calls.clear()
    assert await _chat(user_id=uid) == "first"

    # Admins are never degraded.
    Access.is_admin = True
    _patch_chain(monkeypatch, entries)
    calls.clear()
    assert await _chat(user_id=uid) == "first"


class Out(BaseModel):
    reply: str


async def test_structured_uses_entry_capabilities_and_start_index(monkeypatch):
    _patch_chain(
        monkeypatch,
        [_entry("gemini", "g1", key="A"), _entry("openrouter", "o1/m", key="B")],
    )
    seen = _patch_chat_once(
        monkeypatch, {"gemini/g1": '{"reply": "g"}', "openrouter/o1/m": '{"reply": "o"}'}
    )

    class Ctx:
        model_index = 1
        repair_mode = False

    out = await structured_completion(
        system="s", user_payload={}, schema=Out, ctx=Ctx(), max_attempts=1, user_id=SYSTEM
    )
    assert out.reply == "o"
    assert [c["model"] for c in seen] == ["openrouter/o1/m"]
    # openrouter is not a known json_schema model: JSON mode without a schema.
    assert seen[0]["response_format"] == {"type": "json_object"}


async def test_structured_known_model_gets_schema(monkeypatch):
    _patch_chain(monkeypatch, [_entry("gemini", "gemini-flash-latest", key="A")])
    seen = _patch_chat_once(monkeypatch, {"gemini/gemini-flash-latest": '{"reply": "g"}'})
    await structured_completion(
        system="s", user_payload={}, schema=Out, max_attempts=1, user_id=SYSTEM
    )
    assert seen[0]["response_format"]["type"] == "json_schema"


async def test_embeddings_follow_the_resolved_embedding_model(monkeypatch):
    seen_user: list = []

    async def fake_embedding(user_id):
        seen_user.append(user_id)
        return _entry("gemini", "text-embedding-004", key="EMB-KEY", source="admin")

    monkeypatch.setattr(gateway_llm, "resolve_embedding", fake_embedding)
    sent: dict = {}

    async def fake_client():
        def handler(request: httpx.Request) -> httpx.Response:
            sent.update(json.loads(request.content))
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.5, 0.25]}]})

        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(gateway_llm, "get_http_client", fake_client)
    assert await gateway_llm.embeddings_available(SYSTEM) is True
    vectors = await gateway_llm.embedding_completion(["a"], user_id=SYSTEM)
    assert vectors == [[0.5, 0.25]]
    assert sent["model"] == "gemini/text-embedding-004"
    assert sent["api_key"] == "EMB-KEY"
    assert seen_user == [SYSTEM, SYSTEM]


async def test_embeddings_unavailable_without_a_usable_key(monkeypatch):
    async def none(_user_id):
        return None

    monkeypatch.setattr(gateway_llm, "resolve_embedding", none)
    assert await gateway_llm.embeddings_available(SYSTEM) is False
    with pytest.raises(LlmNotConfigured):
        await gateway_llm.embedding_completion(["a"], user_id=SYSTEM)


async def test_calls_without_an_owner_fail_loudly_even_in_mock_mode(monkeypatch):
    """A forgotten owner must never silently become the admin's keys."""
    from app.llm_access import OwnerRequired

    monkeypatch.setenv("LLM_MODE", "mock")
    with pytest.raises(OwnerRequired):
        await chat_completion(None, model="interview-chat", messages=MESSAGES, user_id=None)
    with pytest.raises(OwnerRequired):
        await structured_completion(system="s", user_payload={}, schema=Out, user_id=None)
    monkeypatch.setenv("LLM_MODE", "live")
    with pytest.raises(OwnerRequired):
        await chat_completion(None, model="interview-chat", messages=MESSAGES)


async def test_keyless_local_embeddings_send_the_placeholder_and_api_base(monkeypatch):
    async def local(owner):
        return _entry("local", "nomic-embed-text", base="http://h:11434/v1", source="admin")

    monkeypatch.setattr(gateway_llm, "resolve_embedding", local)
    sent: dict = {}

    async def fake_client():
        def handler(request: httpx.Request) -> httpx.Response:
            sent.update(json.loads(request.content))
            return httpx.Response(200, json={"data": [{"index": 0, "embedding": [0.1]}]})

        return httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(gateway_llm, "get_http_client", fake_client)
    await gateway_llm.embedding_completion(["a"], user_id=SYSTEM)
    assert sent["model"] == "openai/nomic-embed-text"
    assert sent["api_base"] == "http://h:11434/v1"
    assert sent["api_key"] == gateway_llm.KEYLESS_PLACEHOLDER


async def test_a_stored_key_is_sent_as_is_and_hosted_routes_never_get_the_placeholder():
    assert gateway_llm.request_api_key(_entry("groq", "m", key="REAL")) == "REAL"
    assert gateway_llm.request_api_key(_entry("local", "m", key="REAL", base="http://h")) == "REAL"
    assert gateway_llm.request_api_key(_entry("groq", "m", key=None)) is None
