"""Session lifecycle emits one product event per path."""

import uuid

from app.agents.interviewer import AnswerEvaluation
from app.db.sqlalchemy import SessionFactory
from app.interview.turn_engine import ExplorativeDecision
from app.models.interview import InterviewSession
from app.models.track import InterviewBrief, Track
from app.models.user import User
from app.services.interview_service import (
    _finish,
    abort_session,
    start_session,
    submit_answer,
)


async def _seed() -> tuple[uuid.UUID, uuid.UUID]:
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"an-{uuid.uuid4()}@example.com")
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
        return user.id, track.id


async def test_session_paths_emit_once(clean_users_table, monkeypatch):
    events: list[str] = []

    def spy(name, **_kwargs):
        events.append(name)

    async def fake_turn(*_args, **_kwargs):
        return ExplorativeDecision(
            evaluation=AnswerEvaluation(coverage="partial", strengths=["ok"], gaps=["depth"]),
            decision="follow_up",
            next_question="How would you handle collisions?",
            question_area="Hashmaps",
            move="deepen",
            target_concept="hashmaps",
        )

    monkeypatch.setattr("app.analytics.emit", spy)
    monkeypatch.setattr("app.interview.turn_engine._engine.structured_completion", fake_turn)
    user_id, track_id = await _seed()

    async with SessionFactory() as db:
        user = await db.get(User, user_id)
        assert user is not None
        started = await start_session(db, user, track_id)
        owned = await db.get(InterviewSession, uuid.UUID(started["session"]["id"]))
        assert owned is not None
        await _finish(db, owned)
        started_again = await start_session(db, user, track_id)
        second_id = started_again["session"]["id"]
        await submit_answer(db, user, second_id, "use chaining")
        await abort_session(db, user, second_id)

    assert events.count("session_started") == 2
    assert events.count("session_completed") == 1
    assert events.count("turn_answered") == 1
    assert events.count("session_aborted") == 1
