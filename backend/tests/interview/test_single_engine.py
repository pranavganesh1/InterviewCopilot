"""Tests verifying the adaptive turn engine is the sole interview engine."""

import uuid

import pytest

from app.agents.interviewer import AnswerEvaluation
from app.db.sqlalchemy import SessionFactory
from app.flags import Flag
from app.interview.turn_engine import ExplorativeDecision
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services import interview_service as svc


@pytest.mark.asyncio
async def test_new_sessions_use_adaptive_engine(monkeypatch, clean_users_table):
    backfilled: list[uuid.UUID] = []

    async def fake_backfill(track_id):
        backfilled.append(track_id)

    monkeypatch.setattr("app.services.events.publish_graph_backfill", fake_backfill)

    async def fake_opening(**kwargs):
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="none"),
            decision="next_area",
            next_question="Walk through how indexes speed up queries.",
            question_area="Databases",
            move="deepen",
            target_concept="databases",
        )

    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_opening)

    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"one-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(
            user_id=user.id, track_type="topic", subject="Databases", brief_status="ready"
        )
        db.add(track)
        await db.commit()
        await db.refresh(track)
        # Brief has no concept_graph -> flat graph fallback + graph backfill published.
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={
                    "summary": "Databases",
                    "question_areas": [{"topic": "Indexes", "guidance": "B-trees"}],
                },
            )
        )
        await db.commit()

        started = await svc.start_session(db, user, track.id, mode="strict")
        row = await db.get(InterviewSession, uuid.UUID(started["session"]["id"]))

    assert row is not None
    assert row.engine == "explorative"
    assert row.concept_state == {}
    assert row.agenda is not None
    assert track.id in backfilled


@pytest.mark.asyncio
async def test_finish_legacy_sessions_completes_answered_and_discards_empty(
    monkeypatch, clean_users_table
):
    from scripts.finish_legacy_sessions import finish_legacy_sessions

    dispatched: list[uuid.UUID] = []

    async def spy_feedback(session_id, track_id, user_id, nc=None):
        dispatched.append(session_id)

    monkeypatch.setattr("app.services.interview_service.publish_feedback_job", spy_feedback)

    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"fin-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="ready")
        db.add(track)
        await db.commit()
        await db.refresh(track)

        legacy_answered = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            mode="strict",
            status="in_progress",
            engine="legacy",
        )
        legacy_empty = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            mode="strict",
            status="in_progress",
            engine="legacy",
        )
        explorative_open = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            mode="strict",
            status="in_progress",
            engine="explorative",
        )
        db.add_all([legacy_answered, legacy_empty, explorative_open])
        await db.commit()
        for row in (legacy_answered, legacy_empty, explorative_open):
            await db.refresh(row)

        db.add(
            SessionTurn(
                session_id=legacy_answered.id,
                turn_index=1,
                question_area="Arrays",
                question="Explain arrays.",
                answer="Contiguous memory.",
            )
        )
        db.add(
            SessionTurn(
                session_id=legacy_empty.id,
                turn_index=1,
                question_area="Arrays",
                question="Explain arrays.",
                answer=None,
            )
        )
        await db.commit()

        completed, discarded = await finish_legacy_sessions(db)
        assert (completed, discarded) == (1, 1)

        await db.refresh(legacy_answered)
        await db.refresh(legacy_empty)
        await db.refresh(explorative_open)
        assert legacy_answered.status == "completed"
        assert legacy_empty.status == "discarded"
        assert explorative_open.status == "in_progress"
        assert legacy_answered.id in dispatched

        # Idempotent on second run.
        assert await finish_legacy_sessions(db) == (0, 0)


def test_no_explorative_flag():
    assert "explorative_interviewer" not in [f.value for f in Flag]
