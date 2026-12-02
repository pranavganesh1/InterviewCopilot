"""Close in-progress legacy interview sessions after removing the legacy engine.

Idempotent: safe to run repeatedly on deploy after ``alembic upgrade head``.
Sessions with at least one answered turn are completed and queued for feedback;
empty sessions are marked ``discarded``.
"""

import asyncio
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.db.sqlalchemy import SessionFactory
from app.models.interview import InterviewSession, SessionTurn
from app.services import interview_service

log = get_logger(__name__)


async def finish_legacy_sessions(db: AsyncSession) -> tuple[int, int]:
    """Finish every ``in_progress`` session whose ``engine == 'legacy'``."""
    sessions = (
        (
            await db.execute(
                select(InterviewSession).where(
                    InterviewSession.engine == "legacy",
                    InterviewSession.status == "in_progress",
                )
            )
        )
        .scalars()
        .all()
    )
    completed = 0
    discarded = 0
    now = datetime.now(UTC)
    for session in sessions:
        turns = (
            (
                await db.execute(
                    select(SessionTurn).where(SessionTurn.session_id == session.id)
                )
            )
            .scalars()
            .all()
        )
        has_answer = any(t.answer is not None and str(t.answer).strip() for t in turns)
        if has_answer:
            if await interview_service._finish(db, session):
                completed += 1
        else:
            session.status = "discarded"
            session.completed_at = now
            await db.commit()
            discarded += 1
    log.info(
        "finish_legacy_sessions_done",
        completed=completed,
        discarded=discarded,
    )
    return completed, discarded


async def main() -> None:
    async with SessionFactory() as db:
        await finish_legacy_sessions(db)


if __name__ == "__main__":
    asyncio.run(main())
