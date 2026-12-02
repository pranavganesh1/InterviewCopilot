"""SSE turns commit first, then type the question."""

import json
import uuid
from types import SimpleNamespace

import httpx
import pytest

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.gateway.llm import chat_completion_stream
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc
from app.streaming import turn_events

pytestmark = pytest.mark.asyncio


def _parse(body: str):
    events = []
    for block in body.split("\n\n"):
        if not block.strip():
            continue
        name = ""
        data = ""
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data = line.split(":", 1)[1].strip()
        events.append((name, json.loads(data)))
    return events


def _graph() -> dict:
    nodes = [
        ConceptNode(
            id=f"n{index}",
            name=name,
            area=name,
            bar_depth=2,
            weight=1,
            seed_questions=[f"Walk through {name}."],
        ).model_dump()
        for index, name in enumerate(
            ["Arrays", "Two pointers", "Hash maps", "Trees", "Graphs", "Heaps"]
        )
    ]
    return ConceptGraph.model_validate({"nodes": nodes, "edges": []}).model_dump()


async def _started():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"sse-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Backend", brief_status="ready")
        db.add(track)
        await db.flush()
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "Backend",
                    "question_areas": [{"topic": "Arrays"}],
                    "concept_graph": _graph(),
                },
            )
        )
        await db.commit()
        owner = SimpleNamespace(id=user.id)
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, owner, track.id)
    return owner, started["session"]["id"], create_access_token(str(owner.id))


async def test_stream_event_order(monkeypatch):
    monkeypatch.setenv("STREAM_CHUNK_DELAY_S", "0")
    parts = [
        part
        async for part in turn_events({"turn": {"question": "Hello world"}}, question="Hello world")
    ]
    events = _parse("".join(parts))
    names = [name for name, _ in events]
    assert names[0] == "status"
    assert names[-1] == "final"
    assert all(name == "token" for name in names[1:-1])
    assert "".join(item["t"] for name, item in events if name == "token") == "Hello world"


async def test_final_matches_non_stream_payload(monkeypatch, clean_users_table):
    monkeypatch.setenv("STREAM_CHUNK_DELAY_S", "0")
    from app.main import create_app

    owner, session_id, token = await _started()
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{session_id}/turns/stream",
            json={"answer": "pass"},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200
    events = _parse(response.text)
    final = events[-1][1]
    assert final["evaluation"]["coverage"] == "none"
    assert final["turn"]["question"]
    async with SessionFactory() as db:
        turns = (
            (
                await db.execute(
                    __import__("sqlalchemy")
                    .select(SessionTurn)
                    .where(SessionTurn.session_id == uuid.UUID(session_id))
                )
            )
            .scalars()
            .all()
        )
    assert any(turn.answer == "pass" for turn in turns)
    assert owner.id


async def test_disconnect_turn_persisted(monkeypatch, clean_users_table):
    monkeypatch.setenv("STREAM_CHUNK_DELAY_S", "0")
    from app.main import create_app

    _owner, session_id, token = await _started()
    app = create_app()
    async with (
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
        client.stream(
            "POST",
            f"/api/v1/sessions/{session_id}/turns/stream",
            json={"answer": "pass"},
            cookies={"ic_access": token},
        ) as response,
    ):
        async for _chunk in response.aiter_bytes():
            break
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, uuid.UUID(session_id))
        turns = (
            (
                await db.execute(
                    __import__("sqlalchemy")
                    .select(SessionTurn)
                    .where(SessionTurn.session_id == row.id)
                )
            )
            .scalars()
            .all()
        )
    assert any(turn.answer == "pass" for turn in turns)


async def test_error_event_on_retryable(monkeypatch, clean_users_table):
    from app.main import create_app

    _owner, session_id, token = await _started()

    async def boom(*args, **kwargs):
        raise svc.InterviewRetryableError("down", retry_after=3)

    monkeypatch.setattr(svc, "submit_answer", boom)
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            f"/api/v1/sessions/{session_id}/turns/stream",
            json={"answer": "pass"},
            cookies={"ic_access": token},
        )
    events = _parse(response.text)
    assert events[0][0] == "error"
    assert events[0][1]["detail"] == "turn_retryable"
    assert events[0][1]["retry_after"] == 3


async def test_onboarding_stream(monkeypatch, clean_users_table):
    monkeypatch.setenv("STREAM_CHUNK_DELAY_S", "0")
    from app.main import create_app
    from app.services import onboarding_service

    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"chat-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        token = create_access_token(str(user.id))

    async def fake_chat(*args, **kwargs):
        return {"reply": "Tell me about a project.", "phase": "profile"}

    async def budget_ok(*args, **kwargs):
        return "ok"

    monkeypatch.setattr(onboarding_service, "chat", fake_chat)
    monkeypatch.setattr("app.api.v1.onboarding.budget_state", budget_ok)
    app = create_app()
    from app.api.deps import get_request_mongo

    app.dependency_overrides[get_request_mongo] = lambda: object()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.post(
            "/api/v1/onboarding/chat/stream",
            json={"message": "I built a robot."},
            cookies={"ic_access": token},
        )
    assert response.status_code == 200, response.text
    events = _parse(response.text)
    assert events[0][0] == "status"
    assert events[-1][0] == "final"
    assert events[-1][1]["reply"].startswith("Tell me")


async def test_mock_stream_chunks():
    pieces = [
        piece
        async for piece in chat_completion_stream(
            model="mock-interview-chat",
            messages=[{"role": "user", "content": "Hello world"}],
        )
    ]
    assert "".join(pieces) == "Hello world"
    assert all(1 <= len(piece) <= 8 for piece in pieces)
