"""A failed phase retries, then uses a deterministic stand-in when one exists."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.gateway.llm import LLMCause, LLMGatewayError
from app.main import create_app
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.resilience.incidents import list_incidents

pytestmark = pytest.mark.asyncio


async def _no_sleep(_seconds: float) -> None:
    return None


def _quiet(monkeypatch) -> None:
    monkeypatch.setattr("app.resilience._runner.sleeper", _no_sleep)


async def _started_session(monkeypatch):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"fault-{uuid.uuid4()}@example.com")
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
                content={
                    "summary": "DSA",
                    "competencies": [{"name": "Arrays", "description": "a", "importance": "core"}],
                    "question_areas": [{"topic": "Hashmaps", "guidance": "collisions"}],
                },
            )
        )
        await session.commit()
        user_id = user.id
        track_id = track.id

    from app.agents.interviewer import AnswerEvaluation
    from app.interview.turn_engine import ExplorativeDecision

    async def opening(*_args, **_kwargs):
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="none", strengths=[], gaps=[]),
            decision="next_area",
            next_question="How would you implement a hashmap?",
            question_area="Hashmaps",
            move="deepen",
            target_concept="hashmaps",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", opening)
    token = create_access_token(str(user_id))
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        started = await client.post(
            f"/api/v1/tracks/{track_id}/sessions",
            cookies={"ic_access": token},
        )
    assert started.status_code == 201
    return token, started.json()["session"]["id"], app


async def test_interview_turn_fails_once_recovers(monkeypatch, clean_users_table):
    _quiet(monkeypatch)
    token, sid, app = await _started_session(monkeypatch)
    from app.agents.interviewer import AnswerEvaluation
    from app.interview.turn_engine import ExplorativeDecision

    calls = {"n": 0}

    async def flaky(*_args, **_kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise LLMGatewayError("fault-once", cause=LLMCause.timeout)
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="good", strengths=["clear"], gaps=[]),
            decision="follow_up",
            next_question="What collision strategy would you pick for this hashmap?",
            question_area="Hashmaps",
            move="deepen",
            target_concept="hashmaps",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", flaky)
    answer = "A hashmap hashes each key into a bucket and stores collisions in a chain."
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": answer},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    assert calls["n"] >= 2
    assert "collision strategy" in response.json()["turn"]["question"]


async def test_interview_turn_always_fails_gets_deterministic_question_and_incident(
    monkeypatch, clean_users_table
):
    _quiet(monkeypatch)
    token, sid, app = await _started_session(monkeypatch)

    async def down(*_args, **_kwargs):
        raise LLMGatewayError("fault-interview-down", cause=LLMCause.timeout)

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", down)
    answer = "A hashmap hashes each key into a bucket and stores collisions in a chain."
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": answer},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    assert response.json()["turn"]["question"].strip()
    rows = await list_incidents(module="turn_engine")
    assert any("fault-interview-down" in row.sample_error for row in rows)


async def test_onboarding_llm_down_returns_rule_reply(monkeypatch, clean_users_table):
    _quiet(monkeypatch)
    from app.db.mongo import get_mongo_db
    from app.services import conversation_store

    email = f"rule-{uuid.uuid4()}@example.com"
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        token = create_access_token(str(user.id))
        user_id = str(user.id)

    async def boom(*_args, **_kwargs):
        raise LLMGatewayError("onboarding-down", cause=LLMCause.timeout)

    import app.services.onboarding_service as svc

    monkeypatch.setattr(svc, "run_onboarding_turn", boom)
    app = create_app()
    mongo = get_mongo_db()
    app.state.mongo_db = mongo
    await mongo.onboarding_conversations.delete_many({"user_id": user_id})
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/onboarding/chat",
            json={"message": "I have not used SQL at work."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    assert response.json()["reply"].strip()
    messages = await conversation_store.get_messages(mongo, user_id, limit=10)
    assert any(m.get("role") == "user" for m in messages)
    await mongo.onboarding_conversations.delete_many({"user_id": user_id})


async def test_assistance_llm_down_returns_static_hint(monkeypatch):
    _quiet(monkeypatch)
    from app.agents.assistance import generate_assistance
    from app.resilience.fallbacks import assistance_fallback

    async def down(*_args, **_kwargs):
        raise LLMGatewayError("assist-down", cause=LLMCause.timeout)

    monkeypatch.setattr("app.agents.assistance.structured_completion", down)
    result = await generate_assistance(
        payload={"coding": False, "level": 1, "question": "What is a hashmap?"}
    )
    assert result.content == assistance_fallback("conceptual", 1)


async def test_feedback_llm_down_builds_from_turn_evaluations(monkeypatch, clean_users_table):
    _quiet(monkeypatch)
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"fb-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="SQL")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        interview = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            status="completed",
            completed_at=datetime.now(UTC),
        )
        db.add(interview)
        await db.commit()
        await db.refresh(interview)
        db.add(
            SessionTurn(
                session_id=interview.id,
                turn_index=1,
                question_area="Joins",
                question="When do you use an inner join?",
                answer="An inner join keeps rows that match in both tables.",
                evaluation_coverage="partial",
                evaluation_strengths=["mentions matching rows"],
                evaluation_gaps=[],
            )
        )
        await db.commit()
        session_id = interview.id

    class _Down:
        async def ainvoke(self, _state):
            raise LLMGatewayError("feedback-down", cause=LLMCause.timeout)

    monkeypatch.setattr(
        "app.services.feedback_service.build_feedback_graph",
        lambda **_kwargs: _Down(),
    )
    from app.services.feedback_service import process_session_feedback

    async with SessionFactory() as db:
        result = await process_session_feedback(db, session_id)
    assert result["report"]["content"]["source"] == "turn_evaluations_fallback"
    assert result["report"]["content"]["question_assessments"]


async def test_nats_publish_retries_then_incident(monkeypatch):
    _quiet(monkeypatch)
    calls = {"n": 0}

    async def down():
        calls["n"] += 1
        raise OSError("nats-fault-down")

    monkeypatch.setattr("app.services.events._open_nats", down)
    from app.services.events import _publish_job

    await _publish_job(
        subject="feedback.jobs",
        stream="FEEDBACK",
        body=b"{}",
        log_event="feedback_job_published",
        fail_event="feedback_job_publish_failed",
        fields={"session_id": "s1"},
    )
    assert calls["n"] >= 2
    rows = await list_incidents(module="events")
    assert any("nats-fault-down" in row.sample_error for row in rows)


async def test_s3_upload_retries(monkeypatch):
    _quiet(monkeypatch)
    from app.services.resume_service import upload_resume_pdf

    class _S3:
        def __init__(self):
            self.puts = 0

        def head_bucket(self, **_kwargs):
            return {}

        def put_object(self, **_kwargs):
            self.puts += 1
            if self.puts < 3:
                raise OSError("s3-fault-down")
            return {}

    store = _S3()
    key = await upload_resume_pdf(store, user_id="u1", filename="cv.pdf", data=b"%PDF")
    assert key.endswith("cv.pdf")
    assert store.puts == 3


async def test_interview_turn_without_a_model_is_a_409_not_a_fallback(
    monkeypatch, clean_users_table
):
    _quiet(monkeypatch)
    token, sid, app = await _started_session(monkeypatch)
    from app.llm_access import LlmNotConfigured

    incidents_before = len(await list_incidents(module="turn_engine"))

    async def none_configured(*_args, **_kwargs):
        raise LlmNotConfigured()

    monkeypatch.setattr(
        "app.interview.turn_engine._engine.structured_completion", none_configured
    )
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{sid}/turns",
            json={"answer": "A hashmap hashes each key into a bucket."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 409
    assert response.json()["code"] == "llm_not_configured"
    assert len(await list_incidents(module="turn_engine")) == incidents_before


async def test_onboarding_without_a_model_is_a_409_not_a_rule_reply(monkeypatch, clean_users_table):
    _quiet(monkeypatch)
    from app.llm_access import LlmNotConfigured

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"nokey-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        await session.refresh(user)
        token = create_access_token(str(user.id))

    async def none_configured(*_args, **_kwargs):
        raise LlmNotConfigured()

    import app.services.onboarding_service as svc

    monkeypatch.setattr(svc, "run_onboarding_turn", none_configured)
    app = create_app()
    from app.db.mongo import get_mongo_db

    app.state.mongo_db = get_mongo_db()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/onboarding/chat",
            json={"message": "I have not used SQL at work."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 409
    assert response.json()["code"] == "llm_not_configured"
