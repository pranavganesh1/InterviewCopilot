"""A finished report asks the notifier. The notifier itself does not push."""

import uuid

from app.db.sqlalchemy import SessionFactory
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User
from app.notifications import Notification, notify
from app.workers import feedback_worker


async def test_notify_noop():
    await notify(Notification(user_id="u", kind="report_ready", data={}))


async def test_notify_called_on_report_ready(clean_users_table, monkeypatch):
    seen: list[Notification] = []

    async def spy(note: Notification) -> None:
        seen.append(note)

    async def fake_feedback(_db, _session_id):
        return {"ok": True}

    monkeypatch.setattr(feedback_worker, "process_session_feedback", fake_feedback)
    monkeypatch.setattr("app.notifications.notify", spy)
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"nt-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        session = InterviewSession(track_id=track.id, user_id=user.id)
        db.add(session)
        await db.commit()
        await db.refresh(session)
        session_id = str(session.id)
        user_id = str(user.id)

    await feedback_worker.process_event(
        f'{{"session_id": "{session_id}", "job_id": "job-1"}}'.encode()
    )
    assert len(seen) == 1
    assert seen[0].kind == "report_ready"
    assert seen[0].user_id == user_id
