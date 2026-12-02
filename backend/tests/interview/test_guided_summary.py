"""Guided explorative sessions expose a concept-confidence summary."""

import uuid
from types import SimpleNamespace

import httpx
import pytest

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc

FORBIDDEN = {
    "hire_signal",
    "verdict",
    "bar_depth",
    "bar_coverage",
    "per_concept",
    "beyond_bar",
    "met",
    "score",
}


def _keys(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            found.add(key)
            found |= _keys(item)
    elif isinstance(value, list):
        for item in value:
            found |= _keys(item)
    return found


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


async def _setup():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"sum-{uuid.uuid4()}@example.com")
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
        return (
            SimpleNamespace(id=user.id),
            SimpleNamespace(id=track.id),
            create_access_token(str(user.id)),
        )


async def _start(user, track, *, explorative: bool, mode: str = "strict"):
    async def unlocked(*args, **kwargs):
        return True

    async with SessionFactory() as db:
        if mode == "guided":
            svc.guided_unlocked = unlocked  # type: ignore[method-assign]
        try:
            with override_for_tests(explorative_interviewer=explorative):
                started = await svc.start_session(db, user, track.id, mode=mode)
        finally:
            if mode == "guided":
                from app.services.progression_policy import guided_unlocked

                svc.guided_unlocked = guided_unlocked
    return started["session"]["id"]


@pytest.mark.asyncio
async def test_summary_guided_ok(clean_users_table):
    from app.main import create_app

    user, track, token = await _setup()
    session_id = await _start(user, track, explorative=True, mode="guided")
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, uuid.UUID(session_id))
        row.concept_state = {
            "n0": {"concept_id": "n0", "depth_estimate": 1.0, "confidence": 0.2, "attempts": 1},
            "n1": {"concept_id": "n1", "depth_estimate": 3.0, "confidence": 0.9, "attempts": 2},
        }
        db.add(
            SessionTurn(
                session_id=row.id,
                turn_index=9,
                question_area="Arrays",
                question="Walk through Arrays.",
                answer="indexing",
                concept_id="n0",
                evaluation_strengths=["Indexed a slice"],
                evaluation_gaps=["Skipped complexity", "Skipped complexity", "No edge case"],
            )
        )
        await db.commit()
        await svc.complete_session(db, user, row.id)
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/sessions/{session_id}/summary", cookies={"ic_access": token}
        )
    assert response.status_code == 200, response.text
    body = response.json()
    names = [row["name"] for row in body["concepts"]]
    assert names == ["Arrays", "Two pointers"]
    assert body["concepts"][0]["confidence_band"] == "low"
    assert body["concepts"][0]["confidence_pct"] == 20
    assert body["concepts"][0]["strengths"] == ["Indexed a slice"]
    assert body["concepts"][0]["gaps"] == ["Skipped complexity", "No edge case"]
    assert _keys(body).isdisjoint(FORBIDDEN)


@pytest.mark.asyncio
async def test_summary_strict_404(clean_users_table):
    from app.main import create_app

    user, track, token = await _setup()
    session_id = await _start(user, track, explorative=True, mode="strict")
    async with SessionFactory() as db:
        await svc.complete_session(db, user, uuid.UUID(session_id))
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/sessions/{session_id}/summary", cookies={"ic_access": token}
        )
    assert response.status_code == 404
    assert response.json()["detail"] == "summary_unavailable"


@pytest.mark.asyncio
async def test_summary_legacy_404(clean_users_table, monkeypatch):
    from app.main import create_app

    # The legacy engine asks the model for its opening; no model is configured in tests.
    monkeypatch.setenv("LLM_MODE", "mock")

    user, track, token = await _setup()
    session_id = await _start(user, track, explorative=False)
    async with SessionFactory() as db:
        await svc.complete_session(db, user, uuid.UUID(session_id))
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/sessions/{session_id}/summary", cookies={"ic_access": token}
        )
    assert response.status_code == 404
    assert response.json()["detail"] == "summary_unavailable"


@pytest.mark.asyncio
async def test_summary_has_no_bar_fields(clean_users_table):
    from app.main import create_app

    user, track, token = await _setup()
    session_id = await _start(user, track, explorative=True, mode="guided")
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, uuid.UUID(session_id))
        row.concept_state = {
            "n0": {"concept_id": "n0", "confidence": 0.5, "attempts": 1, "depth_estimate": 2}
        }
        await db.commit()
        await svc.complete_session(db, user, row.id)
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get(
            f"/api/v1/sessions/{session_id}/summary", cookies={"ic_access": token}
        )
    assert response.status_code == 200
    assert _keys(response.json()).isdisjoint(FORBIDDEN)
