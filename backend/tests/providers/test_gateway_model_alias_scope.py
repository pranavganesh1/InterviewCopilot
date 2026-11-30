"""model_alias scoping + chain invariant for injected keys (finding: un-scoped alias).

When a stored key is injected, the effective model (``resolution.model``) must
be provider-scoped, ``model_alias`` must not re-target another provider, and
``chain[0] == resolution.model`` with a non-empty chain — so a per-request key
can never be sent to an un-scoped alias or another provider's deployment.
"""

import json
from uuid import uuid4

import httpx
import pytest

from app import providers_gateway as pg
from app.gateway.llm import chat_completion, clear_model_cooldowns

USER_KEY = "sk-test-USER-SUPERSECRET-DO-NOT-LOG"

PROVIDER = "groq"
DEFAULT_PRIMARY = "interview-chat-groq-byok"


def _user(**overrides):
    values = {"provider": PROVIDER, "api_key": USER_KEY, "source": "user"}
    values.update(overrides)
    return pg.CredentialOverride(**values)


def _store(user):
    async def _lookup(provider, user_id):
        return user, None

    return _lookup


async def _resolve(monkeypatch, user, model="interview-chat", chain=None):
    monkeypatch.setattr(pg, "_lookup_store", _store(user))
    return await pg.apply_credential(
        model, chain or [model, "interview-chat-gemini"], user_id=uuid4()
    )


def _assert_scoped_invariants(result, provider=PROVIDER):
    assert result.api_key == USER_KEY
    # chain[0] == primary; never empty; model == chain[0]
    assert result.chain, "chain must be non-empty when a key is injected"
    assert result.chain[0] == result.model
    # injected key is scoped to the matched provider
    assert pg.provider_for_model(result.model) == provider
    for candidate in result.chain:
        assert pg.provider_for_model(candidate) == provider


@pytest.mark.asyncio
async def test_unscoped_model_alias_is_rejected(monkeypatch):
    """An alias with no provider scope must not receive the injected key."""
    result = await _resolve(monkeypatch, _user(model_alias="my-unscoped-alias"))
    _assert_scoped_invariants(result)
    assert result.model == DEFAULT_PRIMARY
    assert "my-unscoped-alias" not in result.chain


@pytest.mark.asyncio
async def test_cross_provider_model_alias_is_rejected(monkeypatch):
    result = await _resolve(monkeypatch, _user(model_alias="interview-chat-gemini"))
    _assert_scoped_invariants(result)
    assert result.model == DEFAULT_PRIMARY


@pytest.mark.asyncio
async def test_blank_model_alias_is_rejected(monkeypatch):
    result = await _resolve(monkeypatch, _user(model_alias="   "))
    _assert_scoped_invariants(result)
    assert result.model == DEFAULT_PRIMARY


@pytest.mark.asyncio
async def test_provider_prefixed_model_alias_is_used_and_chain_starts_with_primary(monkeypatch):
    alias = "groq/llama-3.3-70b-versatile"
    result = await _resolve(monkeypatch, _user(model_alias=alias))
    _assert_scoped_invariants(result)
    assert result.model == alias
    assert result.chain[0] == alias


@pytest.mark.asyncio
async def test_provider_scoped_byok_alias_is_used(monkeypatch):
    result = await _resolve(monkeypatch, _user(model_alias="interview-chat-groq-byok"))
    _assert_scoped_invariants(result)
    assert result.model == "interview-chat-groq-byok"


@pytest.mark.asyncio
async def test_chain_filtering_keeps_primary_first(monkeypatch):
    """Cross-provider fallbacks are dropped; primary stays chain[0]."""
    result = await _resolve(
        monkeypatch,
        _user(model_alias="my-unscoped-alias"),
        model="interview-chat",
        chain=["interview-chat", "interview-chat-gemini", "interview-chat-openrouter"],
    )
    _assert_scoped_invariants(result)
    assert result.model == DEFAULT_PRIMARY
    assert result.chain[0] == DEFAULT_PRIMARY
    assert len(result.chain) == 1


@pytest.mark.asyncio
async def test_chat_completion_sends_injected_key_only_to_provider_scoped_primary(monkeypatch):
    """End-to-end: chat_completion receives chain[0]==resolution.model==provider-
    scoped primary; injected key never accompanies an un-scoped alias."""
    clear_model_cooldowns()
    user = _user(model_alias="my-unscoped-alias")
    monkeypatch.setattr(pg, "_lookup_store", _store(user))
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await chat_completion(
            client,
            model="interview-chat",
            messages=[{"role": "user", "content": "hi"}],
            user_id=uuid4(),
            max_attempts=1,
        )

    assert [body["model"] for body in seen] == [DEFAULT_PRIMARY]
    assert all(body.get("api_key") == USER_KEY for body in seen)
    assert all(pg.provider_for_model(body["model"]) == PROVIDER for body in seen)
    assert not any("my-unscoped-alias" in body["model"] for body in seen)
