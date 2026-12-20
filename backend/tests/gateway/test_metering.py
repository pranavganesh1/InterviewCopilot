"""Black-box accounting checks with a fake HTTP transport and isolated Mongo."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import httpx
import pytest
from mongomock_motor import AsyncMongoMockClient
from pydantic import BaseModel

from app.gateway import llm
from app.gateway.structured import structured_completion
from app.llm import budget
from tests.llm_stub import entry, stub_resolved_chain

pytestmark = pytest.mark.pure


@pytest.fixture(autouse=True)
def _mock_routes(monkeypatch):
    # Exercise the live code path, but replace all network and credential resolution.
    monkeypatch.setenv("LLM_MODE", "live")
    llm.clear_model_cooldowns()
    monkeypatch.setattr(llm, "get_access", AsyncMock(return_value=SimpleNamespace(is_admin=False)))
    stub_resolved_chain(monkeypatch, entry(source="admin"))
    yield
    llm.clear_model_cooldowns()


class _Result(BaseModel):
    ok: bool


def _response(content, usage):
    return httpx.Response(
        200, json={"choices": [{"message": {"content": content}}], "usage": usage}
    )


async def test_worker_metering_without_mongo_or_meta_counts_both_repair_attempts():
    mongo = AsyncMongoMockClient()["usage"]
    replies = iter(["oops", '{"ok":true}'])
    owner = uuid4()

    def handler(request):
        return _response(next(replies), {"prompt_tokens": 100, "completion_tokens": 20})

    with budget.bind_usage_db(mongo):
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            result = await structured_completion(
                http,
                system="Private instructions",
                user_payload={"input": "private candidate data"},
                schema=_Result,
                user_id=owner,
            )
    assert result.ok
    rows = await mongo.llm_call_logs.find({}).to_list(None)
    assert len(rows) == 2
    assert all(r["user_id"] == str(owner) and r["total_tokens"] == 120 for r in rows)
    assert "private" not in str(rows)
    daily = await mongo.usage_daily.find_one({"user_id": str(owner)})
    assert daily["tokens_in"] == 200 and daily["tokens_out"] == 40
    assert daily["cost_usd"] == pytest.approx(sum(r["estimated_cost_usd"] for r in rows))


@pytest.mark.parametrize("usage", [None, {"prompt_tokens": "bad", "completion_tokens": -1}])
async def test_missing_usage_is_unknown_and_meta_cannot_overwrite_fields(usage):
    mongo = AsyncMongoMockClient()["usage"]
    owner = uuid4()
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda req: _response("ok", usage))
    ) as http:
        await llm.chat_completion(
            http,
            model="interview-chat",
            messages=[],
            mongo_db=mongo,
            user_id=owner,
            meta={"user_id": "other", "estimated_cost_usd": 12, "api_key": "secret-token"},
        )
    row = await mongo.llm_call_logs.find_one({})
    assert row["estimated_cost_usd"] is None
    assert row["user_id"] == str(owner)
    assert "secret-token" not in str(row)
    assert row["prompt_tokens"] is None
    daily = await mongo.usage_daily.find_one({"user_id": str(owner)})
    assert daily["unpriced_calls"] == 1


@pytest.mark.parametrize("failed", ["llm_call_logs", "usage_daily"])
async def test_failed_write_does_not_retry_inference_or_skip_other_write(failed, monkeypatch):
    mongo = AsyncMongoMockClient()["usage"]
    operation = "insert_one" if failed == "llm_call_logs" else "update_one"
    monkeypatch.setattr(mongo[failed], operation, AsyncMock(side_effect=RuntimeError("secret")))
    owner = uuid4()
    requests = []

    def handler(request):
        requests.append(request)
        return _response("kept", {"prompt_tokens": 400, "completion_tokens": 50})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        answer = await llm.chat_completion(
            http, model="interview-chat", messages=[], user_id=owner, mongo_db=mongo
        )
    assert answer == "kept"
    assert len(requests) == 1
    other = "llm_call_logs" if failed == "usage_daily" else "usage_daily"
    assert await mongo[other].count_documents({"user_id": str(owner)}) == 1


async def test_embedding_usage_separate_from_chat_rates(monkeypatch):
    mongo = AsyncMongoMockClient()["usage"]
    owner = uuid4()
    monkeypatch.setattr(
        llm, "resolve_embedding", AsyncMock(return_value=entry("gemini", "embed", source="admin"))
    )

    def handler(request):
        return httpx.Response(
            200,
            json={"data": [{"embedding": [1.0]}], "usage": {"prompt_tokens": 300}},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        monkeypatch.setattr(llm, "get_http_client", AsyncMock(return_value=http))
        with budget.bind_usage_db(mongo):
            assert await llm.embedding_completion(["private"], user_id=owner) == [[1.0]]
    row = await mongo.llm_call_logs.find_one({})
    assert row["operation"] == "embedding" and row["estimated_cost_usd"] is None
    assert row["prompt_tokens"] == 300 and row["completion_tokens"] == 0


async def test_scoped_metering_closes_only_clients_it_owns(monkeypatch):
    borrowed = SimpleNamespace(client=Mock())
    owned = SimpleNamespace(client=Mock())
    monkeypatch.setattr("app.db.mongo.get_mongo_db", Mock(return_value=owned))
    with budget.bind_usage_db(borrowed), budget.bind_usage_db() as inner:
        assert inner is borrowed
    borrowed.client.close.assert_not_called()
    with budget.bind_usage_db() as outer:
        assert outer is owned
    owned.client.close.assert_called_once()
