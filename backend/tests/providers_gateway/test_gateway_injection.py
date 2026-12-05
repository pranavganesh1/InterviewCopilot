"""Verify the resolved provider key is sent to the model and kept out of logs."""

import json
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from mongomock_motor import AsyncMongoMockClient

from app.gateway import llm
from app.llm_access import ResolvedEntry


@pytest.mark.asyncio
async def test_resolved_key_is_sent_to_gateway_but_never_logged(monkeypatch):
    key = "synthetic-test-key"
    model = "groq/llama-3.3-70b-versatile"
    entry = ResolvedEntry(provider="groq", litellm_model=model, api_key=key, source="user")
    mongo = AsyncMongoMockClient()["testdb"]
    log = Mock()
    monkeypatch.setattr(llm, "log", log)
    llm.clear_model_cooldowns()
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "Hello!"}}],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        reply = await llm.chat_completion(
            client,
            model="interview-chat",
            messages=[{"role": "user", "content": "hi"}],
            mongo_db=mongo,
            user_id=uuid4(),
            entries=[entry],
        )

    assert reply == "Hello!"
    assert [(request["model"], request["api_key"]) for request in requests] == [(model, key)]
    logged = await mongo.llm_call_logs.find_one({})
    assert logged is not None
    assert key not in repr(logged)
    assert key not in repr(log.mock_calls)
