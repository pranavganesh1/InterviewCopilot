"""The normal chat endpoint must dispatch active deep-dive turns."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.onboarding.deep_dive import DeepDiveRun, save
from app.services import conversation_store, onboarding_service


@pytest.mark.asyncio
async def test_chat_uses_saved_deep_dive_mode_when_request_has_no_mode(monkeypatch):
    mongo = AsyncMongoMockClient()["test"]
    user_id = str(uuid.uuid4())
    conversation_id = "deep-dive-conversation"
    user = SimpleNamespace(id=uuid.UUID(user_id))
    run = DeepDiveRun(
        run_id="deep-dive-run",
        user_id=user_id,
        conversation_id=conversation_id,
        items=[],
        general_mode=True,
        status="active",
        created_at=datetime.now(UTC),
    )
    await save(mongo, run)
    await mongo[conversation_store.CONVERSATIONS].insert_one(
        {
            "user_id": user_id,
            "active_conversation_id": conversation_id,
            "conversation_mode": "deep_dive",
            "messages": [{"role": "assistant", "content": "Tell me about your work."}],
        }
    )
    monkeypatch.setattr(onboarding_service, "check_chat_rate_limit", _no_rate_limit)
    called = False

    async def deep_dive_reply(**kwargs):
        nonlocal called
        called = True
        assert kwargs["run"].run_id == run.run_id
        return {"reply": "What did you own?", "deep_dive": {"run_id": run.run_id}}

    monkeypatch.setattr("app.onboarding.deep_dive.handle_message", deep_dive_reply)

    result = await onboarding_service.chat(
        db=None,
        mongo_db=mongo,
        user=user,
        message="I built the search optimization.",
    )

    assert called
    assert result["deep_dive"]["run_id"] == run.run_id
    history = await conversation_store.get_messages(mongo, user_id)
    assert [(message["role"], message["content"]) for message in history[-2:]] == [
        ("user", "I built the search optimization."),
        ("assistant", "What did you own?"),
    ]


async def _no_rate_limit(*_args, **_kwargs):
    return None
