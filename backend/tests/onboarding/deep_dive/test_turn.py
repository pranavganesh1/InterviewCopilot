"""Deep-dive control stays in code. The model only extracts."""

import json
import os
from datetime import UTC, datetime

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.gateway.mock import MockMatch, clear_mock_responses, register_mock_response
from app.onboarding.deep_dive import DeepDiveItem, DeepDiveRun, handle_message

pytestmark = pytest.mark.asyncio

CHAT_KEYS = {
    "reply",
    "items_created",
    "items_updated",
    "onboarding_complete",
    "phase",
    "show_goal_menu",
    "preparation_preferences",
    "conversation_mode",
    "show_starters",
    "candidate_background",
    "coach_context",
    "offer_start_interview",
}


def _run(*items: DeepDiveItem, general: bool = False) -> DeepDiveRun:
    return DeepDiveRun(
        run_id="run-1",
        user_id="user-1",
        conversation_id="c1",
        items=list(items),
        general_mode=general,
        status="active",
        created_at=datetime.now(UTC),
    )


def _item(item_id: str, title: str) -> DeepDiveItem:
    return DeepDiveItem(
        vault_item_id=item_id,
        title=title,
        category="project",
        missing=["contribution", "impact", "challenges", "decisions", "achievements"],
    )


@pytest.fixture(autouse=True)
def _mock_llm(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    os.environ["LLM_MODE"] = "mock"
    clear_mock_responses()
    yield
    clear_mock_responses()


async def test_skip_marks_item_and_advances():
    mongo = AsyncMongoMockClient()["test"]
    run = _run(_item("a", "Robot"), _item("b", "Parser"))
    result = await handle_message(
        db=None, mongo_db=mongo, user=None, message="skip", run=run, request_id=None
    )
    assert run.items[0].status == "skipped"
    assert "Parser" in result["reply"]


async def test_stop_ends_run():
    mongo = AsyncMongoMockClient()["test"]
    run = _run(_item("a", "Robot"))
    result = await handle_message(
        db=None,
        mongo_db=mongo,
        user=None,
        message="stop here",
        run=run,
        request_id=None,
    )
    assert run.status == "skipped"
    assert result["reply"] == "No problem — you can continue anytime from your dashboard."


async def test_llm_extraction_flows_to_next_target_chosen_by_code():
    register_mock_response(
        MockMatch(agent="onboarding", contains="deep_dive"),
        json.dumps(
            {
                "reply": "What was the impact?",
                "extracted": [
                    {"vault_item_id": "a", "facet": "impact", "value": "latency dropped"}
                ],
                "new_achievements": [],
                "done": False,
            }
        ),
    )
    mongo = AsyncMongoMockClient()["test"]
    item = _item("a", "Robot")
    run = _run(item)
    await handle_message(
        db=None,
        mongo_db=mongo,
        user=None,
        message="I built the planner myself",
        run=run,
        request_id=None,
    )
    assert item.asked == ["contribution"]


async def test_llm_down_uses_template_question():
    register_mock_response(MockMatch(agent="onboarding", contains="deep_dive"), "not-json")
    register_mock_response(MockMatch(agent="onboarding"), "not-json")
    mongo = AsyncMongoMockClient()["test"]
    run = _run(_item("a", "Robot"))
    result = await handle_message(
        db=None,
        mongo_db=mongo,
        user=None,
        message="I built the planner myself",
        run=run,
        request_id=None,
    )
    assert "which parts did you personally build" in result["reply"]


async def test_general_mode_two_questions_then_done():
    mongo = AsyncMongoMockClient()["test"]
    run = _run(general=True)
    first = await handle_message(
        db=None,
        mongo_db=mongo,
        user=None,
        message="I led the campus fest app",
        run=run,
        request_id=None,
    )
    assert "isn't on your resume" in first["reply"]
    second = await handle_message(
        db=None,
        mongo_db=mongo,
        user=None,
        message="Dean’s list",
        run=run,
        request_id=None,
    )
    assert run.status == "completed"
    assert second["deep_dive"]["progress"]["done"] == 2


async def test_response_shape_compatible_with_chat():
    mongo = AsyncMongoMockClient()["test"]
    run = _run(_item("a", "Robot"))
    result = await handle_message(
        db=None, mongo_db=mongo, user=None, message="skip", run=run, request_id=None
    )
    assert set(result) >= CHAT_KEYS
    assert "deep_dive" in result
