"""Deep-dive runs round-trip, and the prompt follows the latest resume."""

from datetime import UTC, datetime

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.onboarding.deep_dive import (
    DeepDiveRun,
    get_active,
    mark_prompt_dismissed,
    prompt_state,
    save,
    set_latest_resume,
    supersede_active,
)

pytestmark = pytest.mark.asyncio


def _run(run_id: str = "r1", status: str = "active", resume_id: str | None = None) -> DeepDiveRun:
    return DeepDiveRun(
        run_id=run_id,
        user_id="user-1",
        conversation_id="c1",
        resume_id=resume_id,
        items=[],
        general_mode=True,
        status=status,  # type: ignore[arg-type]
        created_at=datetime.now(UTC),
    )


async def test_store_roundtrip():
    mongo = AsyncMongoMockClient()["test"]
    await save(mongo, _run())
    loaded = await get_active(mongo, "user-1")
    assert loaded is not None
    assert loaded.run_id == "r1"
    assert loaded.status == "active"


async def test_supersede_active():
    mongo = AsyncMongoMockClient()["test"]
    await save(mongo, _run())
    await supersede_active(mongo, "user-1")
    assert await get_active(mongo, "user-1") is None


async def test_prompt_state_show_then_hidden_after_dismiss():
    mongo = AsyncMongoMockClient()["test"]
    await set_latest_resume(mongo, "user-1", "resume-a")
    assert await prompt_state(mongo, "user-1") == "show"
    await mark_prompt_dismissed(mongo, "user-1")
    assert await prompt_state(mongo, "user-1") == "hidden"


async def test_prompt_state_shows_again_after_new_resume():
    mongo = AsyncMongoMockClient()["test"]
    await set_latest_resume(mongo, "user-1", "resume-a")
    await mark_prompt_dismissed(mongo, "user-1")
    await set_latest_resume(mongo, "user-1", "resume-b")
    assert await prompt_state(mongo, "user-1") == "show"
