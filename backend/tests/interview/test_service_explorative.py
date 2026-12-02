"""New sessions use the explorative engine only when the flag is on."""

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.agents.interviewer import AnswerEvaluation, TurnDecision
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.turn_engine import EngineResult
from app.models.interview import InterviewSession, SessionTurn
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
                seed_questions=[f"Walk through {name} with one example."],
            ).model_dump()
        )
    return ConceptGraph.model_validate({"nodes": nodes, "edges": []}).model_dump()


async def _user_track():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"ex-{uuid.uuid4()}@example.com")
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


@pytest.mark.asyncio
async def test_new_session_explorative_engine_and_agenda(monkeypatch, clean_users_table):
    user, track = await _user_track()

    async def boom(*args, **kwargs):
        raise AssertionError("opening must not call the interviewer")

    monkeypatch.setattr(svc, "run_interviewer_turn", boom)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id, mode="strict")
    assert started["session"]["id"]
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, uuid.UUID(started["session"]["id"]))
    assert row.engine == "explorative"
    assert row.concept_state == {}
    assert row.agenda["opening_concept_id"]
    assert row.question_plan


@pytest.mark.asyncio
async def test_opening_from_seed_no_llm(monkeypatch, clean_users_table):
    user, track = await _user_track()
    monkeypatch.setattr(
        svc, "run_interviewer_turn", lambda *a, **k: (_ for _ in ()).throw(AssertionError("llm"))
    )
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id)
    question = started["turn"]["question"]
    assert question.startswith("Walk through ")
    async with SessionFactory() as db:
        turn = (
            await db.execute(
                select(SessionTurn).where(
                    SessionTurn.session_id == uuid.UUID(started["session"]["id"])
                )
            )
        ).scalar_one()
    assert turn.move == "opening"
    assert turn.concept_id


@pytest.mark.asyncio
async def test_flag_off_creates_legacy(monkeypatch, clean_users_table):
    user, track = await _user_track()

    async def fake_turn(*args, **kwargs):
        return TurnDecision(
            evaluation={"coverage": "none", "strengths": [], "gaps": []},
            decision="next_area",
            next_question="Legacy opening question?",
            question_area="Arrays",
        )

    monkeypatch.setattr(svc, "run_interviewer_turn", fake_turn)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=False):
            started = await svc.start_session(db, user, track.id)
    assert started["turn"]["question"] == "Legacy opening question?"
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, uuid.UUID(started["session"]["id"]))
    assert row.engine == "legacy"
    assert row.concept_state is None


@pytest.mark.asyncio
async def test_submit_updates_concept_state_atomically(monkeypatch, clean_users_table):
    user, track = await _user_track()
    monkeypatch.setattr(
        svc,
        "run_interviewer_turn",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("legacy")),
    )
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id)
    sid = uuid.UUID(started["session"]["id"])

    async def engine(**kwargs):
        from app.interview.confidence import ConceptConfidence

        return EngineResult(
            decision=TurnDecision(
                evaluation=AnswerEvaluation(coverage="partial", gaps=["thin"]),
                decision="follow_up",
                next_question="Give one example.",
                question_area="Arrays",
            ),
            move="deepen",
            concept_id="n0",
            states={
                "n0": ConceptConfidence(
                    concept_id="n0", attempts=1, depth_estimate=1, confidence=0.2
                )
            },
            graph=ConceptGraph.model_validate(_graph()),
            ladder_level="direct",
            trace={"concept_updates": [{"concept_id": "n0", "demonstrated_depth": 1}]},
        )

    monkeypatch.setattr("app.interview.turn_engine._session.run_explorative_turn", engine)

    async def fail_append(*args, **kwargs):
        raise RuntimeError("commit failed")

    monkeypatch.setattr(svc, "_append_turn", fail_append)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True), pytest.raises(RuntimeError):
            await svc.submit_answer(db, user, sid, "a long enough answer about arrays")
    async with SessionFactory() as db:
        row = await db.get(InterviewSession, sid)
        turn = (
            await db.execute(select(SessionTurn).where(SessionTurn.session_id == sid))
        ).scalar_one()
    assert turn.answer is None
    assert row.concept_state == {}


@pytest.mark.asyncio
async def test_legacy_session_stays_legacy_after_flag_on(monkeypatch, clean_users_table):
    user, track = await _user_track()
    called = {"legacy": 0}

    async def fake_turn(*args, **kwargs):
        called["legacy"] += 1
        return TurnDecision(
            evaluation={"coverage": "none", "strengths": [], "gaps": []},
            decision="next_area",
            next_question="Legacy opening question about arrays?",
            question_area="Arrays",
        )

    monkeypatch.setattr(svc, "run_interviewer_turn", fake_turn)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=False):
            started = await svc.start_session(db, user, track.id)
    sid = uuid.UUID(started["session"]["id"])

    async def explorative(*args, **kwargs):
        raise AssertionError("legacy session must stay legacy")

    monkeypatch.setattr("app.interview.turn_engine._session.run_explorative_turn", explorative)
    monkeypatch.setattr(
        svc,
        "run_interviewer_turn",
        fake_turn,
    )
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            await svc.submit_answer(db, user, sid, "I walk the indexes from the left.")
    assert called["legacy"] >= 1


@pytest.mark.asyncio
async def test_turn_cap_and_deadline_still_complete(monkeypatch, clean_users_table):
    from app.core.config import get_settings

    user, track = await _user_track()
    monkeypatch.setattr(get_settings(), "interview_max_turns", 1)

    async def engine(**kwargs):
        from app.interview.confidence import ConceptConfidence

        return EngineResult(
            decision=TurnDecision(
                evaluation=AnswerEvaluation(coverage="partial", gaps=["thin"]),
                decision="follow_up",
                next_question="Another question?",
                question_area="Arrays",
            ),
            move="deepen",
            concept_id="n0",
            states={"n0": ConceptConfidence(concept_id="n0", attempts=1)},
            graph=ConceptGraph.model_validate(_graph()),
            trace={},
        )

    monkeypatch.setattr("app.interview.turn_engine._session.run_explorative_turn", engine)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id)
            result = await svc.submit_answer(
                db,
                user,
                uuid.UUID(started["session"]["id"]),
                "Arrays store items in contiguous memory.",
            )
    assert result["completed"] is True

    user2, track2 = await _user_track()
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user2, track2.id)
        row = await db.get(InterviewSession, uuid.UUID(started["session"]["id"]))
        row.created_at = datetime.now(UTC) - timedelta(hours=3)
        await db.commit()
        with (
            override_for_tests(explorative_interviewer=True),
            pytest.raises(LookupError, match="deadline_passed"),
        ):
            await svc.submit_answer(db, user2, row.id, "too late to answer this question now")
        await db.refresh(row)
    assert row.status == "completed"


@pytest.mark.asyncio
async def test_guided_assistance_still_works_on_explorative(monkeypatch, clean_users_table):
    user, track = await _user_track()

    async def unlocked(*args, **kwargs):
        return True

    monkeypatch.setattr(svc, "guided_unlocked", unlocked)

    async def assist(**kwargs):
        from app.agents.assistance import AssistanceContent

        return AssistanceContent(level=1, assistance_type="hint", content="Think about the index.")

    monkeypatch.setattr(svc, "run_assistance_turn", assist)
    async with SessionFactory() as db:
        with override_for_tests(explorative_interviewer=True):
            started = await svc.start_session(db, user, track.id, mode="guided")
            granted = await svc.request_assistance(db, user, uuid.UUID(started["session"]["id"]))
    assert granted["assistance_level"] >= 1
