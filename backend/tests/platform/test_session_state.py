"""Resumable session state is the session plus progress."""

import uuid

import httpx

from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User


async def test_session_state_resume_payload(clean_users_table):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"st-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        track = Track(user_id=user.id, track_type="topic", subject="DSA")
        db.add(track)
        await db.commit()
        await db.refresh(track)
        db.add(
            InterviewBrief(
                track_id=track.id,
                version=1,
                content={"summary": "arrays", "competencies": [], "question_areas": []},
            )
        )
        session = InterviewSession(track_id=track.id, user_id=user.id, mode="strict")
        db.add(session)
        await db.commit()
        await db.refresh(session)
        db.add(
            SessionTurn(
                session_id=session.id,
                turn_index=1,
                question_area="Arrays",
                question="What is an array?",
                question_type="open",
            )
        )
        await db.commit()
        user_id, session_id = user.id, session.id

    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        client.cookies.set("ic_access", create_access_token(str(user_id)))
        resp = await client.get(f"/api/v1/sessions/{session_id}/state")
    assert resp.status_code == 200
    body = resp.json()
    assert body["mode"] == "strict"
    assert body["current_turn"]["question"] == "What is an array?"
    assert body["answered_turns"] == []
    assert body["progress"]["question_index"] == 1
    assert "remaining_turns" in body["progress"]
    assert "persona" in body
