"""Tests for Guided mode `coach` move, engine guard enforcement, leak check, and turn cap."""

import uuid
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.agents.interviewer import AnswerEvaluation
from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.agenda import Agenda, AgendaEntry, guard_move
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence
from app.interview.turn_engine import ExplorativeDecision, run_explorative_turn
from app.models.feedback import ProgressionState
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc


def _nodes() -> list[ConceptNode]:
    return [
        ConceptNode(
            id="hash",
            name="Hash maps",
            area="Hash maps",
            bar_depth=2,
            weight=1,
            probes=["collision handling", "load factor"],
            seed_questions=["How does a hash map resolve collisions?"],
        ),
        ConceptNode(
            id="trees",
            name="Trees",
            area="Trees",
            bar_depth=2,
            weight=1,
            probes=["traversal order"],
            seed_questions=["Compare BFS and DFS on a binary tree."],
        ),
        ConceptNode(id="arrays", name="Arrays", area="Arrays", bar_depth=2, weight=1),
        ConceptNode(id="graphs", name="Graphs", area="Graphs", bar_depth=2, weight=1),
        ConceptNode(id="heaps", name="Heaps", area="Heaps", bar_depth=2, weight=1),
        ConceptNode(id="dp", name="Dynamic Programming", area="DP", bar_depth=2, weight=1),
    ]


def _graph() -> ConceptGraph:
    return ConceptGraph(nodes=_nodes(), edges=[])


def _agenda() -> Agenda:
    return Agenda(
        entries=[
            AgendaEntry(concept_id="hash", reason="bar", priority=2),
            AgendaEntry(concept_id="trees", reason="bar", priority=1),
        ],
        time_budget_min=60,
        opening_concept_id="hash",
        created_from="graph",
    )


def _decision(**kwargs) -> ExplorativeDecision:
    base = dict(
        evaluation=AnswerEvaluation(coverage="partial", gaps=["missing collision strategy"]),
        decision="follow_up",
        next_question="Tell me more about hashing.",
        question_area="Hash maps",
        move="deepen",
        target_concept="hash",
    )
    base.update(kwargs)
    return ExplorativeDecision(**base)


def _meta(**kwargs) -> dict:
    meta = {
        "current_id": "hash",
        "time_left_ratio": 0.8,
        "consecutive_same": 0,
        "remaining_turns": 5,
        "turns_in_area": 1,
        "track_id": "track-1",
        "mode": "guided",
        "coach_count": 0,
    }
    meta.update(kwargs)
    return meta


@pytest.mark.asyncio
async def test_guided_weak_answer_forces_coach(monkeypatch):
    move, target, reason = guard_move(
        "switch",
        "trees",
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=1)},
        time_left_ratio=0.8,
        consecutive_same=0,
        current_id="hash",
        mode="guided",
        last_depth=1,
        last_vague=False,
        coach_count=0,
    )
    assert move == "coach"
    assert target == "hash"
    assert reason == "guided_coach"

    calls: list[dict] = []

    async def fake(**kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            return _decision(
                move="switch",
                target_concept="trees",
                evaluation=AnswerEvaluation(coverage="partial", gaps=["no collision detail"]),
            )
        return _decision(
            move="coach",
            target_concept="hash",
            next_question=(
                "Think about what happens when two keys hash to the same bucket. Try again."
            ),
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s1", user_id="u1"),
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=1)},
        agenda=_agenda(),
        turns=[{"concept_id": "hash", "question": "How does a hash map work?"}],
        last_answer="It stores keys and values in an array using a hash function.",
        meta=_meta(mode="guided", coach_count=0),
        mongo_db=None,
    )
    assert result.move == "coach"
    assert result.concept_id == "hash"
    assert result.override_reason == "guided_coach"
    assert len(calls) == 2
    assert "bucket" in result.decision.next_question.lower()


@pytest.mark.asyncio
async def test_guided_idk_answer_coaches(monkeypatch):
    async def boom(**kwargs):
        raise TimeoutError("coach llm unavailable")

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", boom)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s2", user_id="u1"),
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=1)},
        agenda=_agenda(),
        turns=[{"concept_id": "hash", "question": "How does a hash map resolve collisions?"}],
        last_answer="I don't know",
        meta=_meta(mode="guided", coach_count=0),
        mongo_db=None,
    )
    assert result.move == "coach"
    assert result.concept_id == "hash"
    assert result.override_reason == "guided_coach"
    assert (
        result.decision.next_question
        == "Here is a hint: start from Hash maps and think about collision handling. Try again."
    )


def test_coach_capped_at_two_per_concept():
    move, target, reason = guard_move(
        "deepen",
        "hash",
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=2)},
        time_left_ratio=0.8,
        consecutive_same=2,
        current_id="hash",
        mode="guided",
        last_depth=1,
        last_vague=True,
        coach_count=2,
        max_coach=2,
    )
    assert move == "deepen"
    assert target == "hash"
    assert reason is None


def test_strict_never_coaches():
    move, target, reason = guard_move(
        "coach",
        "hash",
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=1)},
        time_left_ratio=0.8,
        consecutive_same=0,
        current_id="hash",
        mode="strict",
        last_depth=1,
        last_vague=True,
        coach_count=0,
    )
    assert move == "deepen"
    assert target == "hash"
    assert reason == "coach_not_in_strict"


@pytest.mark.asyncio
async def test_coach_reply_never_contains_expected_answer(monkeypatch):
    leaked_sentence = (
        "Separate chaining stores colliding entries in a linked list at each bucket."
    )

    async def fake(**kwargs):
        return _decision(
            move="coach",
            target_concept="hash",
            evaluation=AnswerEvaluation(
                coverage="partial",
                gaps=["missed collision strategy"],
                expected_answer_explanation=leaked_sentence,
            ),
            next_question=f"Try again: {leaked_sentence} What else?",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake)
    result = await run_explorative_turn(
        session=SimpleNamespace(id="s3", user_id="u1"),
        graph=_graph(),
        states={"hash": ConceptConfidence(concept_id="hash", attempts=1)},
        agenda=_agenda(),
        turns=[{"concept_id": "hash", "question": "How does a hash map resolve collisions?"}],
        last_answer="Two keys map to the same slot sometimes.",
        meta=_meta(mode="guided", coach_count=0),
        mongo_db=None,
    )
    assert result.move == "coach"
    assert leaked_sentence.lower() not in result.decision.next_question.lower()
    assert (
        result.decision.next_question
        == "Here is a hint: start from Hash maps and think about collision handling. Try again."
    )


async def _seed_guided_session():
    graph = ConceptGraph(nodes=_nodes(), edges=[]).model_dump()
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"coach-{uuid.uuid4()}@example.com")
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
                version=1,
                content={
                    "summary": "DSA",
                    "question_areas": [{"topic": "Hash maps"}],
                    "concept_graph": graph,
                },
            )
        )
        db.add(ProgressionState(track_id=track.id, strict_completed=3, guided_state="UNLOCKED"))
        await db.commit()
        return user, track


@pytest.mark.asyncio
async def test_coach_turns_do_not_count_toward_turn_cap(monkeypatch, clean_users_table):
    monkeypatch.setenv("INTERVIEW_MAX_TURNS", "3")
    get_settings.cache_clear()
    try:
        user, track = await _seed_guided_session()
        async with SessionFactory() as db:
            with override_for_tests(explorative_interviewer=True):
                started = await svc.start_session(db, user, track.id, mode="guided")
            sid = uuid.UUID(started["session"]["id"])
            row = await db.get(InterviewSession, sid)
            row.engine = "explorative"
            if not row.concept_state:
                row.concept_state = {}
            await db.commit()

        async def fake_llm(**kwargs):
            payload = kwargs.get("user_payload") or {}
            if payload.get("last_answer", "").startswith("Good"):
                return _decision(
                    move="neighbour",
                    target_concept="trees",
                    decision="next_area",
                    next_question="Compare BFS and DFS on a binary tree.",
                    evaluation=AnswerEvaluation(
                        coverage="good",
                        strengths=["Chaining and open addressing explained clearly"],
                    ),
                )
            return _decision(
                move="coach",
                target_concept="hash",
                next_question="Consider what structure sits at each bucket when keys collide.",
                evaluation=AnswerEvaluation(coverage="partial", gaps=["no collision detail"]),
            )

        monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_llm)

        async with SessionFactory() as db:
            # Turn 1 (opening) answered weakly -> coach turn 2 created; cap count = 1 < 3
            r1 = await svc.submit_answer(
                db, user, sid, "Hash maps store pairs in buckets with a hash function."
            )
            assert r1["completed"] is False

            # Turn 2 (coach 1) answered weakly -> coach turn 3 created; cap count = 1 < 3
            r2 = await svc.submit_answer(
                db, user, sid, "Maybe we just put them next to each other?"
            )
            assert r2["completed"] is False

            # Turn 3 (coach 2) answered -> coach_count is 2, moves to trees -> cap count = 1 < 3!
            r3 = await svc.submit_answer(
                db,
                user,
                sid,
                "Good: separate chaining uses linked lists or open addressing probes.",
            )
            assert r3["completed"] is False
    finally:
        get_settings.cache_clear()


@pytest.mark.asyncio
async def test_coach_turn_marked_assisted(monkeypatch, clean_users_table):
    user, track = await _seed_guided_session()
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id, mode="guided")
        sid = uuid.UUID(started["session"]["id"])
        row = await db.get(InterviewSession, sid)
        row.engine = "explorative"
        if not row.concept_state:
            row.concept_state = {}
        await db.commit()

    async def fake_llm(**kwargs):
        return _decision(
            move="coach",
            target_concept="hash",
            next_question="Think about what happens on a hash collision. Try again.",
            evaluation=AnswerEvaluation(coverage="partial", gaps=["missed collisions"]),
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_llm)

    async with SessionFactory() as db:
        res = await svc.submit_answer(
            db, user, sid, "A hash map hashes keys into an array index."
        )
        assert res["completed"] is False
        turns = (
            (
                await db.execute(
                    select(SessionTurn)
                    .where(SessionTurn.session_id == sid)
                    .order_by(SessionTurn.turn_index)
                )
            )
            .scalars()
            .all()
        )
        assert len(turns) == 2
        assert turns[1].move == "coach"
        assert turns[1].assisted is True

        # Answering the coach turn keeps assisted=True on that turn.
        await svc.submit_answer(db, user, sid, "Oh, separate chaining handles collisions!")
        await db.refresh(turns[1])
        assert turns[1].assisted is True


def test_explorative_prompt_sections():
    from app.llm.prompts import render_prompt

    strict = render_prompt("interviewer_explorative", "interview-chat", section="strict").system
    guided = render_prompt("interviewer_explorative", "interview-chat", section="guided").system
    assert "Ask one question at a time" in strict
    assert "Do not praise or give the answer." in strict
    assert "When move is coach:" not in strict
    assert "Ask one question at a time" in guided
    assert "When move is coach:" in guided
    assert "Do not praise or give the answer." not in guided

