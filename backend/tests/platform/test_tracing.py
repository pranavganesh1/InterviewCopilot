"""One interview turn emits HTTP, phase, and gateway spans."""

import json
import uuid

import httpx
import pytest
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from app.core.security import create_access_token
from app.core.tracing import shutdown_tracing, use_exporter
from app.db.sqlalchemy import SessionFactory
from app.gateway.mock import MockMatch, clear_mock_responses, register_mock_response
from app.models.track import InterviewBrief, Track
from app.models.user import User

DECISION = json.dumps(
    {
        "evaluation": {"coverage": "partial", "strengths": ["clear"], "gaps": []},
        "decision": "follow_up",
        "next_question": "How does a hashmap handle collisions?",
        "question_area": "Hashmaps",
    }
)


@pytest.fixture
def tracing(monkeypatch):
    exporter = InMemorySpanExporter()
    use_exporter(exporter)
    monkeypatch.setenv("OTEL_ENABLED", "true")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_BASE_DELAY_S", "0")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_OPENING_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_OPENING_BASE_DELAY_S", "0")
    monkeypatch.setattr("app.gateway.mock.mock_mode_enabled", lambda model: True)
    monkeypatch.setattr("app.gateway.chains.model_for", lambda model, index: "interview-chat")
    register_mock_response(MockMatch(agent="interviewer"), DECISION)
    yield exporter
    clear_mock_responses()
    shutdown_tracing()
    use_exporter(None)


async def test_one_turn_produces_http_phase_and_llm_spans(tracing, clean_users_table):
    from app.main import create_app

    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"otel-{uuid.uuid4()}@example.com")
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
                    "summary": "DSA basics",
                    "competencies": [
                        {"name": "Arrays", "description": "arrays", "importance": "core"}
                    ],
                    "question_areas": [{"topic": "Hashmaps", "guidance": "collisions"}],
                },
            )
        )
        await session.commit()
        track_id = track.id
    token = create_access_token(str(user.id))
    app = create_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        opened = await client.post(
            f"/api/v1/tracks/{track_id}/sessions", cookies={"ic_access": token}
        )
        assert opened.status_code == 201
        session_id = opened.json()["session"]["id"]
        answered = await client.post(
            f"/api/v1/sessions/{session_id}/turns",
            cookies={"ic_access": token},
            json={"answer": "A hashmap stores each key in a bucket chosen by its hash code."},
        )
        assert answered.status_code == 200
    names = {item.name for item in tracing.get_finished_spans()}
    assert "http" in names
    assert "phase:interview_turn" in names
    assert "llm:interview-chat" in names
