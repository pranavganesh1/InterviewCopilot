"""Explorative columns, metrics cascade, mastery key, and trace index."""

import uuid

import pytest
from pymongo.errors import DuplicateKeyError
from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert

from app.db.mongo import get_mongo_db
from app.db.sqlalchemy import SessionFactory
from app.interview.turn_engine import ensure_trace_indexes
from app.models.interview import InterviewSession
from app.models.metrics import SessionMetrics, UserConceptMastery
from app.models.track import Track
from app.models.user import User


@pytest.mark.asyncio
async def test_new_columns_exist(clean_users_table):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"sc-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Arrays", brief_status="ready")
        session.add(track)
        await session.flush()
        row = InterviewSession(
            track_id=track.id,
            user_id=user.id,
            concept_state={"arrays": {"confidence": 0.4}},
            engine="explorative",
        )
        session.add(row)
        await session.commit()
        fresh = await session.get(InterviewSession, row.id)
    assert fresh.concept_state["arrays"]["confidence"] == 0.4
    assert fresh.engine == "explorative"


@pytest.mark.asyncio
async def test_session_metrics_cascade_on_user_delete(clean_users_table):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"mt-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Arrays", brief_status="ready")
        session.add(track)
        await session.flush()
        interview = InterviewSession(track_id=track.id, user_id=user.id, engine="explorative")
        session.add(interview)
        await session.flush()
        session.add(
            SessionMetrics(
                session_id=interview.id,
                user_id=user.id,
                track_id=track.id,
                engine="explorative",
                mode="strict",
                verdict="hire",
                turns=3,
            )
        )
        await session.commit()
        user_id = user.id
        await session.execute(delete(User).where(User.id == user_id))
        await session.commit()
        left = await session.get(SessionMetrics, interview.id)
    assert left is None


@pytest.mark.asyncio
async def test_mastery_pk_upsert(clean_users_table):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"ms-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.commit()
        user_id = user.id
    async with SessionFactory() as session:
        stmt = insert(UserConceptMastery).values(
            user_id=user_id,
            concept_key="two pointer",
            depth_estimate=1.0,
            confidence=0.4,
            sessions=1,
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["user_id", "concept_key"],
            set_={"confidence": 0.8, "sessions": 2},
        )
        await session.execute(stmt)
        await session.execute(stmt)
        await session.commit()
        row = await session.get(UserConceptMastery, (user_id, "two pointer"))
    assert row.confidence == 0.8
    assert row.sessions == 2


@pytest.mark.asyncio
async def test_trace_index_unique():
    mongo = get_mongo_db()
    await ensure_trace_indexes(mongo)
    coll = mongo.interview_traces
    session_id = str(uuid.uuid4())
    await coll.delete_many({"session_id": session_id})
    await coll.insert_one({"session_id": session_id, "turn_index": 1, "created_at": None})
    with pytest.raises(DuplicateKeyError):
        await coll.insert_one({"session_id": session_id, "turn_index": 1})
    await coll.delete_many({"session_id": session_id})
