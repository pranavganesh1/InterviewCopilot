"""Cross-session question history on a track."""

from sqlalchemy import select

from app.agents.question_dedupe import fingerprint_tuple
from app.models.interview import InterviewSession, SessionTurn

_HISTORY_CAP = 80


async def track_history(db, user_id, track_id, exclude_session_id=None) -> list[dict]:
    """Questions already asked on this track, oldest first. Any session status counts.

    Every session's opening question is kept. Other turns are capped so a long
    track does not send its whole history.
    """
    try:
        stmt = (
            select(
                InterviewSession.id,
                SessionTurn.turn_index,
                SessionTurn.question,
                SessionTurn.question_area,
            )
            .join(InterviewSession, SessionTurn.session_id == InterviewSession.id)
            .where(
                InterviewSession.track_id == track_id,
                InterviewSession.user_id == user_id,
            )
            .order_by(SessionTurn.asked_at.asc(), SessionTurn.turn_index.asc())
        )
        if exclude_session_id is not None:
            stmt = stmt.where(InterviewSession.id != exclude_session_id)
        result = await db.execute(stmt)
    except Exception:
        return []
    rows = [
        {
            "session_id": str(session_id),
            "turn_index": turn_index,
            "question": question,
            "area": area or "",
            "fingerprint": list(fingerprint_tuple(question)),
        }
        for session_id, turn_index, question, area in result.all()
        if question
    ]
    openings = [row for row in rows if row["turn_index"] == 1]
    others = [row for row in rows if row["turn_index"] != 1][-_HISTORY_CAP:]
    kept = {id(row) for row in openings + others}
    return [row for row in rows if id(row) in kept]
