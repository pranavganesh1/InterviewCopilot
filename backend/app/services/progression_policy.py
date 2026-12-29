from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.feedback import FeedbackReport, ProgressionState
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import Track

GUIDED_UNLOCK_AFTER = 3
VALID_MODES = frozenset({"strict", "guided"})


async def guided_unlocked(db: AsyncSession, track_id) -> bool:
    prog = (
        await db.execute(select(ProgressionState).where(ProgressionState.track_id == track_id))
    ).scalar_one_or_none()
    return prog is not None and prog.guided_state == "UNLOCKED"


async def apply_progression(db: AsyncSession, track_id) -> dict:
    """Project session credits inside the caller's report transaction.

    A ready report (unique by session) is the durable credit. Lock the parent
    before counting, including when this is the first report for the track.
    """
    await db.execute(select(Track.id).where(Track.id == track_id).with_for_update())
    await db.flush()
    prog = await db.scalar(
        select(ProgressionState)
        .where(ProgressionState.track_id == track_id)
        .execution_options(populate_existing=True)
    )
    if prog is None:
        prog = ProgressionState(track_id=track_id)
        db.add(prog)
        await db.flush()
    answered = (
        select(SessionTurn.id)
        .where(SessionTurn.session_id == InterviewSession.id, SessionTurn.answer.op("~")(r"\S"))
        .exists()
    )
    prog.strict_completed = await db.scalar(
        select(func.count())
        .select_from(InterviewSession)
        .join(FeedbackReport, FeedbackReport.session_id == InterviewSession.id)
        .where(
            InterviewSession.track_id == track_id,
            InterviewSession.mode == "strict",
            InterviewSession.status == "completed",
            FeedbackReport.track_id == track_id,
            FeedbackReport.user_id == InterviewSession.user_id,
            FeedbackReport.status == "ready",
            answered,
        )
    )
    if prog.strict_completed >= GUIDED_UNLOCK_AFTER:
        prog.guided_state = "UNLOCKED"
    return {"strict_completed": prog.strict_completed, "guided_state": prog.guided_state}
