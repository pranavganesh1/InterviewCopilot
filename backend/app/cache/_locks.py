"""Postgres row and advisory locks. The lock lasts until the transaction ends."""

import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def session_lock(db: AsyncSession, session_id: uuid.UUID) -> None:
    """Block until this transaction holds the interview_sessions row."""
    await db.execute(
        text("SELECT id FROM interview_sessions WHERE id = :id FOR UPDATE"),
        {"id": session_id},
    )


@asynccontextmanager
async def advisory_lock(db: AsyncSession, key: str) -> AsyncIterator[None]:
    await db.execute(
        text("SELECT pg_advisory_xact_lock(hashtext(:key))"),
        {"key": key},
    )
    yield
