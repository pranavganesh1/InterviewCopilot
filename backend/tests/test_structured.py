import httpx
import pytest
from pydantic import BaseModel

from app.gateway.llm import LLMGatewayError
from app.gateway.structured import structured_completion
from app.llm_access import SYSTEM
from tests.llm_stub import stub_resolved_chain


@pytest.fixture(autouse=True)
def _resolved_chain(monkeypatch):
    stub_resolved_chain(monkeypatch)


class Out(BaseModel):
    reply: str
    count: int


def _client(handler):
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.asyncio
async def test_valid_json_parses_first_try():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"choices": [{"message": {"content": '{"reply": "hi", "count": 2}'}}]}
        )

    async with _client(handler) as client:
        out = await structured_completion(
            client, system="s", user_payload={"x": 1}, schema=Out, user_id=SYSTEM
        )
    assert out.reply == "hi"
    assert out.count == 2


@pytest.mark.asyncio
async def test_fenced_json_parses_without_repair():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": '```json\n{"reply": "hi", "count": 3}\n```'}}]
            },
        )

    async with _client(handler) as client:
        out = await structured_completion(
            client, system="s", user_payload={}, schema=Out, user_id=SYSTEM
        )
    assert out.count == 3


@pytest.mark.asyncio
async def test_repairs_after_invalid_json():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        content = "not json at all" if calls["n"] == 1 else '{"reply": "fixed", "count": 1}'
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    async with _client(handler) as client:
        out = await structured_completion(
            client, system="s", user_payload={}, schema=Out, user_id=SYSTEM
        )
    assert calls["n"] == 2
    assert out.reply == "fixed"


@pytest.mark.asyncio
async def test_raises_after_second_failure():
    from app.gateway.llm import LLMCause

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": "still not json"}}]})

    async with _client(handler) as client:
        with pytest.raises(LLMGatewayError) as ei:
            await structured_completion(
                client, system="s", user_payload={}, schema=Out, user_id=SYSTEM
            )
    assert ei.value.cause == LLMCause.schema_rejected
