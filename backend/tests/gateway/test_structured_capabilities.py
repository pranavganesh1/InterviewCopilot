"""Structured output follows the capabilities of the resolved model."""

import json

import httpx
import pytest
from pydantic import BaseModel

from app.gateway._capabilities import capabilities_for, provider_of
from app.gateway.structured import response_format_for, structured_completion
from app.llm_access import SYSTEM
from tests.llm_stub import entry, stub_resolved_chain


class Out(BaseModel):
    reply: str
    count: int


def _body(content: str):
    return {"choices": [{"message": {"content": content}}]}


def test_known_models_use_json_schema():
    for model in ("groq/openai/gpt-oss-120b", "gemini/gemini-flash-latest"):
        fmt = response_format_for(model, Out, repair_mode=False)
        assert fmt is not None
        assert fmt["type"] == "json_schema"
        assert "reply" in json.dumps(fmt)


def test_unknown_models_use_json_mode_without_schema():
    for model in ("openrouter/meta-llama/llama-3.3-70b-instruct", "nim/x/y", "openai/llama3.1:8b"):
        assert response_format_for(model, Out, repair_mode=False) == {"type": "json_object"}


def test_repair_mode_forces_prompt_only():
    assert response_format_for("groq/openai/gpt-oss-120b", Out, repair_mode=True) is None


def test_capabilities_lookup():
    assert capabilities_for("gemini/anything").json_schema is True
    unknown = capabilities_for("somewhere/model")
    assert (unknown.json_mode, unknown.json_schema, unknown.timeout_s) == (True, False, None)
    assert provider_of("openai/llama3.1:8b") == "local"
    assert provider_of("nim/nvidia/x") == "nim"
    assert provider_of("plain") is None


@pytest.mark.asyncio
async def test_local_model_gets_json_mode_and_parses_prose_wrapped_json(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "live")
    stub_resolved_chain(
        monkeypatch, entry("local", "llama3.1:8b", key=None, api_base="http://127.0.0.1:11434/v1")
    )
    seen: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        raw = 'Sure! ```json {"reply": "kept", "count": 4} ``` hope it helps'
        return httpx.Response(200, json=_body(raw))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        out = await structured_completion(
            client,
            system="Be brief.",
            user_payload={"q": 1},
            schema=Out,
            max_attempts=1,
            user_id=SYSTEM,
        )
    assert out.reply == "kept"
    assert out.count == 4
    assert seen["body"]["response_format"] == {"type": "json_object"}
    assert seen["body"]["api_base"] == "http://127.0.0.1:11434/v1"
    assert seen["body"]["api_key"] == "not-needed"  # placeholder for a keyless local server
    system = seen["body"]["messages"][0]["content"]
    assert "reply" in system
