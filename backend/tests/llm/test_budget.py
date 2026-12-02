"""Daily budget: record cost, degrade the chain, block new work, keep a live interview."""

import httpx
import pytest

from app.llm.budget import apply_budget, budget_state, open_budget_incident
from app.llm_access import SYSTEM
from tests.interview.test_submit_atomic import _start
from tests.llm_stub import GROQ_MODEL, entry, stub_resolved_chain


@pytest.mark.asyncio
async def test_cost_recorded_per_call(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "live")
    stub_resolved_chain(monkeypatch, entry(source="admin"))
    from mongomock_motor import AsyncMongoMockClient

    from app.gateway.llm import chat_completion, clear_model_cooldowns

    clear_model_cooldowns()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 1000, "total_tokens": 2000},
            },
        )

    mongo = AsyncMongoMockClient()["budget"]
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await chat_completion(
            client,
            model="interview-chat",
            user_id=SYSTEM,
            messages=[{"role": "user", "content": "hi"}],
            mongo_db=mongo,
            meta={"user_id": "user-budget"},
            max_attempts=1,
        )
    log = await mongo.llm_call_logs.find_one({"model": GROQ_MODEL})
    assert log["estimated_cost_usd"] > 0
    usage = await mongo.usage_daily.find_one({"user_id": "user-budget"})
    assert usage["tokens_in"] == 1000
    assert usage["cost_usd"] > 0


def test_degrade_keeps_only_the_last_entry():
    chain = [entry("gemini", "g"), entry("openrouter", "o"), entry("groq", "r")]
    assert apply_budget(chain, "degrade") == [chain[-1]]
    assert apply_budget(chain, "ok") == chain


def test_exhausted_raises():
    from app.llm.budget import BudgetExhausted

    with pytest.raises(BudgetExhausted):
        apply_budget([entry()], "exhausted")


@pytest.mark.asyncio
async def test_exhausted_blocks_new_session_429(monkeypatch, clean_users_table):
    async def exhausted(user_id, mongo_db=None):
        return "exhausted"

    async def opened(user_id, state):
        return None

    monkeypatch.setattr("app.api.v1.interviews.budget_state", exhausted)
    monkeypatch.setattr("app.api.v1.interviews.open_budget_incident", opened)

    async def should_not_start(*args, **kwargs):
        raise AssertionError("start_session should not run")

    monkeypatch.setattr("app.services.interview_service.run_interviewer_turn", should_not_start)
    import uuid

    from app.core.security import create_access_token
    from app.db.sqlalchemy import SessionFactory
    from app.main import create_app
    from app.models.track import InterviewBrief, Track
    from app.models.user import User

    async with SessionFactory() as session:
        user = User(google_sub=f"b-{uuid.uuid4()}", email=f"b-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        session.add(track)
        await session.commit()
        await session.refresh(track)
        session.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={"summary": "s", "competencies": [], "question_areas": []},
            )
        )
        await session.commit()
        token = create_access_token(str(user.id))
        track_id = track.id
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            cookies={"ic_access": token},
        )
    assert response.status_code == 429
    assert response.json()["detail"] == "daily_limit_reached"


@pytest.mark.asyncio
async def test_exhausted_mid_session_continues(monkeypatch, clean_users_table):
    token, sid, app = await _start(monkeypatch)

    async def exhausted(user_id, mongo_db=None):
        return "exhausted"

    monkeypatch.setattr("app.api.v1.interviews.budget_state", exhausted)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "Buckets and hashing."},
            cookies={"ic_access": token},
        )
    assert response.status_code != 429
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_budget_incident_opened():
    from app.resilience.incidents import list_incidents

    user = "budget-incident-user"
    await open_budget_incident(user, "degrade")
    rows = await list_incidents(module="llm.budget")
    assert any(row.cause == "degrade" and row.status == "open" for row in rows)
    assert await budget_state("missing-user") in {"ok", "degrade", "exhausted"}


@pytest.mark.asyncio
async def test_spend_on_a_users_own_key_is_not_budgeted(monkeypatch):
    """BYOK spend is the user's own money: it must not count toward the admin-key cap."""
    monkeypatch.setenv("LLM_MODE", "live")
    stub_resolved_chain(monkeypatch, entry(source="user"))
    from mongomock_motor import AsyncMongoMockClient

    from app.gateway.llm import chat_completion, clear_model_cooldowns

    clear_model_cooldowns()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 1000, "total_tokens": 2000},
            },
        )

    mongo = AsyncMongoMockClient()["budget-byok"]
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        await chat_completion(
            client,
            model="interview-chat",
            user_id=SYSTEM,
            messages=[{"role": "user", "content": "hi"}],
            mongo_db=mongo,
            meta={"user_id": "user-byok"},
            max_attempts=1,
        )
    assert await mongo.llm_call_logs.find_one({"model": GROQ_MODEL}) is not None
    assert await mongo.usage_daily.find_one({"user_id": "user-byok"}) is None
