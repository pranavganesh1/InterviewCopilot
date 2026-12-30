"""Portable candidate records with explicit field and ownership boundaries."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.interview import InterviewSession as Session
from app.models.interview import SessionTurn as Turn
from app.models.track import Track
from app.models.user import User
from app.models.vault import VaultItem


async def practice_export(db: AsyncSession, user: User) -> dict:
    async def rows(query):
        return [dict(row) for row in (await db.execute(query)).mappings()]

    owned = (Track.user_id == user.id, Session.user_id == user.id)
    return {
        "version": 1,
        "profile": {
            key: getattr(user, key)
            for key in (
                "name",
                "email",
                "professional_title",
                "introduction",
                "skills",
                "education",
            )
        },
        "vault": await rows(
            select(VaultItem.category, VaultItem.title, VaultItem.details, VaultItem.source)
            .where(VaultItem.user_id == user.id)
            .order_by(VaultItem.id)
        ),
        "tracks": await rows(
            select(
                Track.id,
                Track.track_type,
                Track.subject,
                Track.company,
                Track.jd_text,
                Track.status,
                Track.archived_at,
            )
            .where(Track.user_id == user.id)
            .order_by(Track.created_at, Track.id)
        ),
        "sessions": await rows(
            select(
                Session.id,
                Session.track_id,
                Session.mode,
                Session.status,
                Session.created_at,
                Session.completed_at,
            )
            .join(Track, Track.id == Session.track_id)
            .where(*owned)
            .order_by(Session.created_at)
        ),
        "turns": await rows(
            select(
                Turn.session_id,
                Turn.turn_index,
                Turn.question_area,
                Turn.question_type,
                Turn.question,
                Turn.answer,
                Turn.assisted,
                Turn.asked_at,
                Turn.answered_at,
            )
            .join(Session, Session.id == Turn.session_id)
            .join(Track, Track.id == Session.track_id)
            .where(*owned)
            .order_by(Turn.session_id, Turn.turn_index)
        ),
    }
