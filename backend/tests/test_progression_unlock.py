"""Tests for count-based Guided unlock (3 completed Strict sessions) and admin override."""

import uuid

import httpx
import pytest
from sqlalchemy import select

from app.agents.feedback_agent import (
    AssessedCompetency,
    FeedbackReportContent,
    QuestionEvidence,
)
from app.agents.interviewer import TurnDecision
from app.core.config import get_settings
from app.core.security import create_access_token
from app.db.sqlalchemy import SessionFactory
from app.main import create_app
from app.models.feedback import ProgressionState
from app.models.interview import InterviewSession, SessionTurn
from app.models.track import InterviewBrief, Track
from app.models.user import User


def _strong_report(mode: str = "strict") -> FeedbackReportContent:
    return FeedbackReportContent(
        session_mode=mode,
        summary_overview="Strong answers throughout.",
        coverage_status="COMPLETE",
        question_assessments=[
            QuestionEvidence(
                turn_index=1,
                coverage="excellent",
                observation="Clear and thorough",
                evidence_excerpt="O(1) amortized lookup",
            )
        ],
        competency_assessments=[
            AssessedCompetency(
                competency_name="DSA",
                assessment_status="ASSESSED",
                level="strong",
                observation="Mastered core concepts",
                confidence="HIGH",
            )
        ],
        strengths=["Depth and clarity"],
        improvement_areas=[],
        unassessed_topics=[],
        recommendations=[],
    )


async def _create_track_and_user(*, email: str | None = None):
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}",
            email=email or f"prog-{uuid.uuid4()}@example.com",
        )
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
                content={
                    "summary": "DSA",
                    "competencies": [
                        {"name": "DSA", "description": "algorithms", "importance": "core"}
                    ],
                    "question_areas": [{"topic": "Hashmaps", "guidance": "collisions"}],
                },
            )
        )
        await db.commit()
        return user, track


async def _add_session_with_turn(
    track_id, user_id, *, mode: str = "strict", status: str = "completed"
):
    async with SessionFactory() as db:
        s = InterviewSession(track_id=track_id, user_id=user_id, mode=mode, status=status)
        db.add(s)
        await db.commit()
        await db.refresh(s)
        db.add(
            SessionTurn(
                session_id=s.id,
                turn_index=1,
                question_area="Hashmaps",
                question="Explain collisions?",
                answer="chaining and open addressing",
            )
        )
        await db.commit()
        return s.id


@pytest.mark.asyncio
async def test_unlocks_on_third_completed_strict(monkeypatch, clean_users_table):
    import app.services.feedback_service as svc

    async def fake_run_feedback(*args, **kwargs):
        return _strong_report("strict")

    monkeypatch.setattr(svc, "run_feedback_agent", fake_run_feedback)

    user, track = await _create_track_and_user()
    sids = [
        await _add_session_with_turn(track.id, user.id, mode="strict", status="completed")
        for _ in range(3)
    ]

    async with SessionFactory() as db:
        for i, sid in enumerate(sids, start=1):
            res = await svc.process_session_feedback(db, sid)
            assert res["progression"]["strict_completed"] == i
            if i < 3:
                assert res["progression"]["guided_state"] == "LOCKED"
            else:
                assert res["progression"]["guided_state"] == "UNLOCKED"

        prog = (
            await db.execute(select(ProgressionState).where(ProgressionState.track_id == track.id))
        ).scalar_one()
        assert prog.strict_completed == 3
        assert prog.guided_state == "UNLOCKED"

    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        r = await client.get(
            f"/api/v1/tracks/{track.id}/progression",
            cookies={"ic_access": create_access_token(str(user.id))},
        )
    assert r.status_code == 200
    assert r.json() == {
        "track_id": str(track.id),
        "strict_completed": 3,
        "guided_state": "UNLOCKED",
        "guided_available": True,
    }


@pytest.mark.asyncio
async def test_abandoned_strict_does_not_count(monkeypatch, clean_users_table):
    import app.services.feedback_service as svc

    async def fake_run_feedback(*args, **kwargs):
        return _strong_report("strict")

    monkeypatch.setattr(svc, "run_feedback_agent", fake_run_feedback)

    user, track = await _create_track_and_user()
    aborted_id = await _add_session_with_turn(track.id, user.id, mode="strict", status="aborted")
    discarded_id = await _add_session_with_turn(
        track.id, user.id, mode="strict", status="discarded"
    )

    async with SessionFactory() as db:
        res1 = await svc.process_session_feedback(db, aborted_id)
        res2 = await svc.process_session_feedback(db, discarded_id)
        assert res1 == {"skipped": "session_not_completed"}
        assert res2 == {"skipped": "session_not_completed"}
        prog = (
            await db.execute(select(ProgressionState).where(ProgressionState.track_id == track.id))
        ).scalar_one_or_none()
        assert prog is None


@pytest.mark.asyncio
async def test_guided_session_does_not_count(monkeypatch, clean_users_table):
    import app.services.feedback_service as svc

    async def fake_run_feedback(*args, **kwargs):
        return _strong_report("guided")

    monkeypatch.setattr(svc, "run_feedback_agent", fake_run_feedback)

    user, track = await _create_track_and_user()
    guided_id = await _add_session_with_turn(track.id, user.id, mode="guided", status="completed")

    async with SessionFactory() as db:
        res = await svc.process_session_feedback(db, guided_id)
        assert res["progression"]["strict_completed"] == 0
        assert res["progression"]["guided_state"] == "LOCKED"


@pytest.mark.asyncio
async def test_admin_can_start_guided_when_locked(monkeypatch, clean_users_table):
    admin_email = f"admin-{uuid.uuid4()}@example.com"
    monkeypatch.setenv("ADMIN_EMAILS", admin_email)
    get_settings.cache_clear()
    try:
        async def fake_turn(*args, **kwargs):
            return TurnDecision(
                evaluation={"coverage": "none", "strengths": [], "gaps": []},
                decision="next_area",
                next_question="Walk through hash collisions.",
                question_area="Hashmaps",
            )

        monkeypatch.setattr("app.services.interview_service.run_interviewer_turn", fake_turn)

        admin, admin_track = await _create_track_and_user(email=admin_email)
        student, student_track = await _create_track_and_user()

        app = create_app()
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            prog_admin = await client.get(
                f"/api/v1/tracks/{admin_track.id}/progression",
                cookies={"ic_access": create_access_token(str(admin.id))},
            )
            assert prog_admin.status_code == 200
            assert prog_admin.json()["guided_state"] == "LOCKED"
            assert prog_admin.json()["guided_available"] is True

            start_admin = await client.post(
                f"/api/v1/tracks/{admin_track.id}/sessions",
                json={"mode": "guided"},
                cookies={"ic_access": create_access_token(str(admin.id))},
            )
            assert start_admin.status_code == 201
            assert start_admin.json()["session"]["mode"] == "guided"

            prog_student = await client.get(
                f"/api/v1/tracks/{student_track.id}/progression",
                cookies={"ic_access": create_access_token(str(student.id))},
            )
            assert prog_student.status_code == 200
            assert prog_student.json()["guided_available"] is False

            start_student = await client.post(
                f"/api/v1/tracks/{student_track.id}/sessions",
                json={"mode": "guided"},
                cookies={"ic_access": create_access_token(str(student.id))},
            )
            assert start_student.status_code == 403
    finally:
        get_settings.cache_clear()
