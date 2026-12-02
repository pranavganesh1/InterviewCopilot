"""Explorative completion writes a hire signal, metrics and mastery."""

import uuid
from types import SimpleNamespace

import pytest

from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.models.interview import InterviewSession, SessionTurn
from app.models.metrics import SessionMetrics, UserConceptMastery
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc


def _graph() -> dict:
    nodes = []
    for index, name in enumerate(
        ["Arrays", "Two pointers", "Hash maps", "Trees", "Graphs", "Heaps"]
    ):
        nodes.append(
            ConceptNode(
                id=f"n{index}",
                name=name,
                area=name,
                bar_depth=2,
                weight=1,
                seed_questions=[f"Walk through {name}."],
            ).model_dump()
        )
    return ConceptGraph.model_validate({"nodes": nodes, "edges": []}).model_dump()


async def _user_track():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"c-{uuid.uuid4()}@example.com")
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
        return SimpleNamespace(id=user.id), SimpleNamespace(id=track.id)


async def _start(user, track, *, explorative: bool):
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=explorative):
            started = await svc.start_session(db, user, track.id, mode="strict")
    return uuid.UUID(started["session"]["id"])


@pytest.mark.asyncio
async def test_completion_writes_hire_signal_and_metrics(clean_users_table):
    user, track = await _user_track()
    session_id = await _start(user, track, explorative=True)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        row.concept_state = {
            "n0": {
                "concept_id": "n0",
                "depth_estimate": 3.0,
                "confidence": 0.8,
                "weight_sum": 1.0,
                "attempts": 1,
                "vague_count": 0,
                "evidence": [],
            }
        }
        db.add(
            SessionTurn(
                session_id=session_id,
                turn_index=0,
                question_area="Arrays",
                question="Walk through Arrays.",
                answer="A full walk through of indexing and slices on arrays.",
                move="deepen",
                concept_id="n0",
            )
        )
        await db.commit()
        await svc.complete_session(db, user, session_id)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        metrics = await db.get(SessionMetrics, session_id)
    assert row.status == "completed"
    assert row.hire_signal["verdict"]
    assert metrics is not None
    assert metrics.verdict == row.hire_signal["verdict"]
    assert metrics.turns == 2
    assert metrics.moves_by_type["deepen"] == 1
    assert metrics.moves_by_type["opening"] == 1


@pytest.mark.asyncio
async def test_mastery_blend(clean_users_table):
    user, track = await _user_track()
    session_id = await _start(user, track, explorative=True)
    async with SessionFactory() as db:
        db.add(
            UserConceptMastery(
                user_id=user.id,
                concept_key="array",
                track_id=track.id,
                depth_estimate=1.0,
                confidence=0.2,
                sessions=1,
            )
        )
        row = await db.get(InterviewSession, session_id)
        row.concept_state = {
            "n0": {
                "concept_id": "n0",
                "depth_estimate": 3.0,
                "confidence": 0.8,
                "attempts": 1,
            }
        }
        await db.commit()
        await svc.complete_session(db, user, session_id)
    async with SessionFactory() as db:
        mastery = await db.get(UserConceptMastery, (user.id, "array"))
    assert mastery.sessions == 2
    assert mastery.depth_estimate == pytest.approx(0.6 * 3.0 + 0.4 * 1.0)
    assert mastery.confidence == pytest.approx(0.6 * 0.8 + 0.4 * 0.2)
    assert mastery.last_session_id == session_id


@pytest.mark.asyncio
async def test_metrics_failure_does_not_block_completion(monkeypatch, clean_users_table):
    user, track = await _user_track()
    session_id = await _start(user, track, explorative=True)

    async def boom(*args, **kwargs):
        raise RuntimeError("metrics down")

    monkeypatch.setattr("app.interview.turn_engine._completion._write_metrics", boom)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        row.concept_state = {
            "n0": {
                "concept_id": "n0",
                "depth_estimate": 2.0,
                "confidence": 0.7,
                "attempts": 1,
            }
        }
        await db.commit()
        await svc.complete_session(db, user, session_id)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        metrics = await db.get(SessionMetrics, session_id)
    assert row.status == "completed"
    assert row.hire_signal["verdict"]
    assert metrics is None


@pytest.mark.asyncio
async def test_aborted_session_no_signal(clean_users_table):
    user, track = await _user_track()
    session_id = await _start(user, track, explorative=True)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        row.concept_state = {"n0": {"concept_id": "n0", "attempts": 1, "depth_estimate": 1}}
        await db.commit()
        await svc.abort_session(db, user, session_id)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        metrics = await db.get(SessionMetrics, session_id)
    assert row.status == "aborted"
    assert row.hire_signal is None
    assert metrics is None


@pytest.mark.asyncio
async def test_legacy_session_no_signal(clean_users_table, monkeypatch):
    # The legacy engine asks the model for its opening; no model is configured in tests.
    monkeypatch.setenv("LLM_MODE", "mock")
    user, track = await _user_track()
    session_id = await _start(user, track, explorative=False)
    async with SessionFactory() as db:
        await svc.complete_session(db, user, session_id)
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, session_id)
        metrics = await db.get(SessionMetrics, session_id)
    assert row.engine == "legacy"
    assert row.status == "completed"
    assert row.hire_signal is None
    assert metrics is None
