"""Session row locks block a second transaction until the first commits."""

import asyncio
import uuid

import pytest

from app.cache import session_lock
from app.db.sqlalchemy import SessionFactory
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User


async def test_session_lock_serialises_two_transactions(clean_users_table):
    async with SessionFactory() as session:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"lock-{uuid.uuid4()}@example.com")
        session.add(user)
        await session.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Locks")
        session.add(track)
        await session.flush()
        interview = InterviewSession(user_id=user.id, track_id=track.id)
        session.add(interview)
        await session.commit()
        session_id = interview.id

    async with SessionFactory() as holder:
        await session_lock(holder, session_id)

        async def contender() -> None:
            async with SessionFactory() as other:
                await session_lock(other, session_id)

        with pytest.raises(TimeoutError):
            await asyncio.wait_for(contender(), 0.5)
        await holder.commit()
