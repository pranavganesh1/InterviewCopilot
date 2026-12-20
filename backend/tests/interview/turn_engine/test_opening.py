"""Tests for model-generated opening questions and seed fallback on failure/timeout."""

import uuid
from types import SimpleNamespace

import pytest

from app.agents.interviewer import AnswerEvaluation
from app.db.sqlalchemy import SessionFactory
from app.interview.agenda import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.turn_engine import ExplorativeDecision, run_explorative_turn, start_explorative
from app.models.interview import InterviewSession
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc


def _nodes() -> list[ConceptNode]:
    return [
        ConceptNode(
            id="arrays",
            name="Arrays",
            area="Arrays",
            bar_depth=2,
            weight=1,
            seed_questions=["Walk through Arrays with an example."],
        ),
        ConceptNode(
            id="hash",
            name="Hash maps",
            area="Hash maps",
            bar_depth=2,
            weight=2,
            seed_questions=["How does a hash map resolve collisions?"],
        ),
        ConceptNode(id="two", name="Two pointers", area="Two pointers", bar_depth=2, weight=1),
        ConceptNode(id="trees", name="Trees", area="Trees", bar_depth=2, weight=1),
        ConceptNode(id="graphs", name="Graphs", area="Graphs", bar_depth=2, weight=1),
        ConceptNode(id="heap", name="Heaps", area="Heaps", bar_depth=2, weight=1),
    ]


def _graph() -> ConceptGraph:
    return ConceptGraph(nodes=_nodes(), edges=[])


def _agenda(opening_id: str = "hash") -> Agenda:
    return Agenda(
        entries=[
            AgendaEntry(concept_id=opening_id, reason="bar", priority=2),
            AgendaEntry(concept_id="arrays", reason="bar", priority=1),
        ],
        time_budget_min=60,
        opening_concept_id=opening_id,
        created_from="graph",
    )


@pytest.mark.asyncio
async def test_opening_question_comes_from_model(monkeypatch, clean_users_table):
    async def fake(**kwargs):
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="none"),
            decision="next_area",
            next_question="Q-model",
            question_area="Hash maps",
            move="opening" if False else "deepen",
            target_concept="hash",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)

    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"open-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=2,
                content={
                    "summary": "DSA",
                    "question_areas": [{"topic": "Hash maps"}],
                    "concept_graph": _graph().model_dump(),
                },
            )
        )
        await db.commit()

        started = await svc.start_session(db, user, track.id, mode="strict")
    assert started["turn"]["question"] == "Q-model"


@pytest.mark.asyncio
async def test_opening_falls_back_to_seed_on_timeout(monkeypatch, clean_users_table):
    monkeypatch.setenv("RESILIENCE_INTERVIEW_OPENING_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_OPENING_BASE_DELAY_S", "0")

    called = {"count": 0}

    async def timeout_llm(**kwargs):
        called["count"] += 1
        raise TimeoutError("opening timed out")

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", timeout_llm)

    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"to-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=2,
                content={
                    "summary": "DSA",
                    "question_areas": [{"topic": "Hash maps"}],
                    "concept_graph": _graph().model_dump(),
                },
            )
        )
        await db.commit()

        session = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            mode="strict",
            duration_minutes=60,
            question_plan=[{"_brief_version": 2}],
        )
        db.add(session)
        await db.commit()
        await db.refresh(session)

        decision = await start_explorative(
            db,
            session,
            {"summary": "DSA", "concept_graph": _graph().model_dump()},
            user=user,
        )
    assert called["count"] >= 1
    assert decision.next_question
    assert getattr(decision, "move", None) == "opening"
    assert session.question_plan[0]["_brief_version"] == 2
    opening_id = session.agenda["opening_concept_id"]
    expected_seed = (
        next(n.seed_questions[0] for n in _nodes() if n.id == opening_id)
        if any(n.id == opening_id and n.seed_questions for n in _nodes())
        else None
    )
    if expected_seed:
        assert called["count"] >= 1
    assert decision.next_question == expected_seed


@pytest.mark.asyncio
async def test_opening_targets_agenda_opening_concept(monkeypatch):
    seen: dict = {}

    async def fake(**kwargs):
        seen["payload"] = kwargs.get("user_payload")
        seen["timeout_s"] = kwargs.get("timeout_s")
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="none"),
            decision="next_area",
            next_question="Explain collision resolution in hash maps.",
            question_area="Hash maps",
            move="deepen",
            target_concept="hash",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    meta = {
        "current_id": "hash",
        "mode": "strict",
        "persona_id": "friendly",
        "candidate_snapshot": {"title": "Backend Engineer"},
        "prior_questions": ["Old question 1?"],
        "timeout_s": 12.0,
    }
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s1", user_id="u1"),
        graph=_graph(),
        states={},
        agenda=_agenda(opening_id="hash"),
        turns=[],
        last_answer=None,
        meta=meta,
        mongo_db=None,
        opening=True,
    )
    assert meta["move_hint"] == "opening"
    assert result.move == "opening"
    assert result.concept_id == "hash"
    assert seen["timeout_s"] == 12.0
    assert seen["payload"]["opening_concept"]["id"] == "hash"
    assert seen["payload"]["candidate_snapshot"] == {"title": "Backend Engineer"}
    assert seen["payload"]["persona_id"] == "friendly"
    assert seen["payload"]["mode"] == "strict"
    assert seen["payload"]["prior_questions"] == ["Old question 1?"]
    assert result.states == {}
