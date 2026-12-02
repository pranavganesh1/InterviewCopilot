"""Parity tests for adaptive turn engine: cross-session history, difficulty target, turn cap."""

import uuid

import pytest

from app.agents.interviewer import AnswerEvaluation
from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.agenda import Agenda, AgendaEntry
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.confidence import ConceptConfidence
from app.interview.turn_engine import (
    ExplorativeDecision,
    build_payload,
    decide_explorative,
    start_explorative,
)
from app.models.interview import InterviewSession, SessionTurn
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
            seed_questions=["Walk through dynamic array resizing."],
            probes=["amortized cost of append"],
        ),
        ConceptNode(
            id="hash",
            name="Hash maps",
            area="Hash maps",
            bar_depth=2,
            weight=2,
            seed_questions=["How does a hash map handle collisions?"],
            probes=["load factor and rehashing"],
        ),
        ConceptNode(id="two", name="Two pointers", area="Two pointers", bar_depth=2, weight=1),
        ConceptNode(id="trees", name="Trees", area="Trees", bar_depth=2, weight=1),
        ConceptNode(id="graphs", name="Graphs", area="Graphs", bar_depth=2, weight=1),
        ConceptNode(id="heap", name="Heaps", area="Heaps", bar_depth=2, weight=1),
    ]


def _graph() -> ConceptGraph:
    return ConceptGraph(nodes=_nodes(), edges=[])


def _agenda() -> Agenda:
    return Agenda(
        entries=[
            AgendaEntry(concept_id="hash", reason="bar", priority=2),
            AgendaEntry(concept_id="arrays", reason="bar", priority=1),
        ],
        time_budget_min=60,
        opening_concept_id="hash",
        created_from="graph",
    )


@pytest.mark.asyncio
async def test_no_question_repeats_across_sessions(monkeypatch, clean_users_table):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"par-{uuid.uuid4()}@example.com")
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
                    "concept_graph": _graph().model_dump(),
                },
            )
        )
        # 4 earlier sessions on the same track with prior questions.
        prior_qs = [
            "How does a hash map handle collisions?",
            "Walk through dynamic array resizing.",
            "When would you use two pointers over a hash map?",
            "How does BFS differ from DFS on a tree?",
        ]
        for q_text in prior_qs:
            old = InterviewSession(
                track_id=track.id, user_id=user.id, mode="strict", status="completed"
            )
            db.add(old)
            await db.flush()
            db.add(
                SessionTurn(
                    session_id=old.id,
                    turn_index=1,
                    question_area="Hash maps",
                    question=q_text,
                    answer="Some previous answer",
                    concept_id="hash",
                    move="opening",
                )
            )
        # 5th session starting now.
        s5 = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            mode="strict",
            status="in_progress",
            engine="explorative",
        )
        db.add(s5)
        await db.commit()
        await db.refresh(s5)

        seen_payloads: list[dict] = []

        async def fake_opening(**kwargs):
            seen_payloads.append(kwargs.get("user_payload") or {})
            if len(seen_payloads) == 1:
                # Model tries to repeat session 1's question.
                return ExplorativeDecision(
                    evaluation=AnswerEvaluation(coverage="none"),
                    decision="next_area",
                    next_question="How does a hash map handle collisions?",
                    question_area="Hash maps",
                    move="deepen",
                    target_concept="hash",
                )
            return ExplorativeDecision(
                evaluation=AnswerEvaluation(coverage="none"),
                decision="next_area",
                next_question="Why does a poor hash function degrade lookup to O(n)?",
                question_area="Hash maps",
                move="deepen",
                target_concept="hash",
            )

        monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_opening)
        decision = await start_explorative(
            db,
            s5,
            {"summary": "DSA", "concept_graph": _graph().model_dump()},
            user=user,
        )
        assert len(seen_payloads) == 2
        for q_text in prior_qs:
            assert q_text in seen_payloads[0]["prior_questions"]
        assert decision.next_question == "Why does a poor hash function degrade lookup to O(n)?"

        # Now add turn 1 to s5 and test decide_explorative when retry ALSO repeats -> seed fallback.
        db.add(
            SessionTurn(
                session_id=s5.id,
                turn_index=1,
                question_area="Hash maps",
                question=decision.next_question,
                concept_id="hash",
                move="opening",
            )
        )
        await db.commit()

        async def always_repeats(**kwargs):
            seen_payloads.append(kwargs.get("user_payload") or {})
            return ExplorativeDecision(
                evaluation=AnswerEvaluation(
                    coverage="good",
                    strengths=["All keys map to one bucket so scanning takes linear time"],
                ),
                decision="follow_up",
                next_question="When would you use two pointers over a hash map?",
                question_area="Hash maps",
                move="deepen",
                target_concept="hash",
            )

        monkeypatch.setattr(
            "app.interview.turn_engine._engine.structured_completion", always_repeats
        )
        turn2 = await decide_explorative(
            db,
            s5,
            {"summary": "DSA", "concept_graph": _graph().model_dump()},
            last_answer="All keys map to one bucket so scanning takes linear time.",
            mongo_db=None,
        )
        assert turn2.next_question not in prior_qs
        assert turn2.next_question != decision.next_question


def test_difficulty_target_follows_confidence():
    cases = [
        (None, "foundational"),
        (0.2, "foundational"),
        (0.5, "intermediate"),
        (0.85, "advanced"),
    ]
    for conf, expected in cases:
        states = (
            {}
            if conf is None
            else {"hash": ConceptConfidence(concept_id="hash", attempts=1, confidence=conf)}
        )
        payload = build_payload(
            graph=_graph(),
            states=states,
            agenda=_agenda(),
            turns=[],
            last_answer="an answer",
            mode="strict",
            persona_id=None,
            time_left_ratio=0.8,
            remaining_turns=5,
            candidate_snapshot={},
            relevant_experience=[],
            nudges=[],
            current_id="hash",
        )
        assert payload["difficulty_target"] == expected


@pytest.mark.asyncio
async def test_turn_cap_applies_to_adaptive_engine(monkeypatch, clean_users_table):
    monkeypatch.setenv("INTERVIEW_MAX_TURNS", "2")
    get_settings.cache_clear()
    try:
        async with SessionFactory() as db:
            user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"cap-{uuid.uuid4()}@example.com")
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
                        "concept_graph": _graph().model_dump(),
                    },
                )
            )
            await db.commit()

            with override_for_tests(explorative_interviewer=True):
                started = await svc.start_session(db, user, track.id, mode="strict")
            sid = uuid.UUID(started["session"]["id"])

            async def fake_turn(**kwargs):
                return ExplorativeDecision(
                    evaluation=AnswerEvaluation(
                        coverage="good",
                        strengths=["Clear explanation of collision handling"],
                    ),
                    decision="next_area",
                    next_question="How does dynamic array resizing achieve O(1) amortized append?",
                    question_area="Arrays",
                    move="neighbour",
                    target_concept="arrays",
                )

            monkeypatch.setattr(
                "app.interview.turn_engine._engine.structured_completion", fake_turn
            )
            r1 = await svc.submit_answer(
                db, user, sid, "Separate chaining keeps a linked list per bucket."
            )
            assert r1["completed"] is False

            r2 = await svc.submit_answer(
                db, user, sid, "Doubling capacity spreads O(n) copies across n appends."
            )
            assert r2["completed"] is True
    finally:
        get_settings.cache_clear()
