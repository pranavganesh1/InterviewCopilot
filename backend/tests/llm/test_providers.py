"""Provider registry: chains, env gating, and capability timeouts."""

from pathlib import Path

import httpx
import pytest
import yaml

from app.llm.providers import chain_for, enabled_aliases, get_alias

ROOT = Path(__file__).resolve().parents[3]
KEYS = (
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "OPENROUTER_API_KEY",
    "LOCAL_LLM_BASE_URL",
    "LOCAL_LLM_MODEL",
)


def _keys(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("LLM_CHAIN_CHAT", "LLM_CHAIN_JSON", "LLM_CHAIN_EMBED", *KEYS):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "groq-test")
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-test")


def test_default_chain_matches_current_two_tier(monkeypatch):
    _keys(monkeypatch)
    assert chain_for("interview-chat") == ["interview-chat", "interview-chat-gemini"]
    assert chain_for("structured-json") == ["structured-json", "structured-json-gemini"]


def test_env_chain_order_respected(monkeypatch):
    _keys(monkeypatch)
    monkeypatch.setenv("OPENROUTER_API_KEY", "or-test")
    monkeypatch.setenv(
        "LLM_CHAIN_CHAT",
        "interview-chat-openrouter,interview-chat,interview-chat-gemini",
    )
    assert chain_for("interview-chat") == [
        "interview-chat-openrouter",
        "interview-chat",
        "interview-chat-gemini",
    ]


def test_alias_disabled_without_env(monkeypatch):
    _keys(monkeypatch)
    monkeypatch.setenv(
        "LLM_CHAIN_CHAT",
        "interview-chat,interview-chat-openrouter,interview-chat-gemini",
    )
    assert "interview-chat-openrouter" not in enabled_aliases()
    assert chain_for("interview-chat") == ["interview-chat", "interview-chat-gemini"]


def test_unknown_alias_raises_keyerror():
    with pytest.raises(KeyError):
        get_alias("not-a-real-alias")


@pytest.mark.asyncio
async def test_capability_timeout_used_by_gateway(monkeypatch):
    _keys(monkeypatch)
    monkeypatch.setenv("LLM_MODE", "live")
    seen: list[float] = []

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    real_post = httpx.AsyncClient.post

    async def spy(self, url, **kwargs):
        if kwargs.get("timeout") is not None:
            seen.append(float(kwargs["timeout"]))
        return await real_post(self, url, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "post", spy)
    from app.gateway.llm import chat_completion, clear_model_cooldowns

    clear_model_cooldowns()

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        content = await chat_completion(
            client,
            model="interview-chat",
            messages=[{"role": "user", "content": "hi"}],
            max_attempts=1,
        )
    assert content == "ok"
    assert seen[0] == get_alias("interview-chat").capabilities.timeout_s


def test_litellm_config_has_all_registry_aliases():
    registry = yaml.safe_load((ROOT / "backend/app/llm/providers/aliases.yaml").read_text())
    litellm = yaml.safe_load((ROOT / "infra/litellm/config.yaml").read_text())
    configured = {row["model_name"] for row in litellm["model_list"]}
    for row in registry["aliases"]:
        if row["provider"] == "mock":
            continue
        assert row["alias"] in configured
