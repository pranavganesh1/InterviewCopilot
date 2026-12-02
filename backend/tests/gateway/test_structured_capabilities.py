"""Structured output follows the alias capabilities."""

import json

import httpx
import pytest
from pydantic import BaseModel

from app.gateway.structured import response_format_for, structured_completion
from app.llm.providers import get_alias


class Out(BaseModel):
    reply: str
    count: int


def _body(content: str):
    return {"choices": [{"message": {"content": content}}]}


def test_groq_uses_json_schema():
    spec = get_alias("structured-json")
    fmt = response_format_for(spec, Out, repair_mode=False)
    assert fmt is not None
    assert fmt["type"] == "json_schema"
    assert "reply" in json.dumps(fmt)


def test_openrouter_uses_json_object():
    spec = get_alias("structured-json-openrouter")
    fmt = response_format_for(spec, Out, repair_mode=False)
    assert fmt == {"type": "json_object"}


def test_repair_mode_forces_prompt_only():
    spec = get_alias("structured-json")
    assert response_format_for(spec, Out, repair_mode=True) is None


@pytest.mark.asyncio
async def test_local_uses_prompt_only_and_parses_prose_wrapped_json(monkeypatch):
    monkeypatch.setenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("LOCAL_LLM_MODEL", "llama3.1:8b")
    monkeypatch.setenv("LLM_MODE", "live")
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
            model="structured-json-local",
            max_attempts=1,
        )
    assert out.reply == "kept"
    assert out.count == 4
    assert seen["body"].get("response_format") is None
    system = seen["body"]["messages"][0]["content"]
    assert "Return only JSON" in system
    assert "reply" in system
