"""Delivery and transaction invariants for the report worker."""

import asyncio

import pytest
from sqlalchemy import func, select, update

from app.db.sqlalchemy import SessionFactory
from app.models.feedback import FeedbackReport, ProgressionState
from app.models.interview import SessionTurn
from app.services import feedback_service as service
from tests.test_progression_unlock import (
    _add_session_with_turn,
    _create_track_and_user,
    _strong_report,
)


@pytest.fixture
def calls(monkeypatch):
    seen = []

    async def grade(**kwargs):
        seen.append(kwargs["meta"]["session_id"])
        await asyncio.sleep(0.05)
        return _strong_report()

    monkeypatch.setattr(service, "run_feedback_agent", grade)
    return seen


async def process(sid):
    async with SessionFactory() as db:
        return await service.process_session_feedback(db, sid)


async def test_duplicate_deliveries_cannot_unlock_guided(calls, clean_users_table):
    user, track = await _create_track_and_user()
    sid = await _add_session_with_turn(track.id, user.id)
    results = await asyncio.gather(process(sid), process(sid))
    results.append(await process(sid))
    for result in results:
        assert result["progression"] == {"strict_completed": 1, "guided_state": "LOCKED"}
    assert len({r["report"]["id"] for r in results}) == 1
    assert calls == [str(sid)]


async def test_concurrent_distinct_sessions_count_once_each(calls, clean_users_table):
    user, track = await _create_track_and_user()
    ids = [await _add_session_with_turn(track.id, user.id) for _ in range(3)]
    await asyncio.gather(*(process(sid) for sid in ids))
    async with SessionFactory() as db:
        state = (await db.scalars(select(ProgressionState))).one()
        assert state.strict_completed == 3
        assert state.guided_state == "UNLOCKED"


@pytest.mark.parametrize("answer", [None, "", "  \t\n "])
async def test_no_credit_without_a_submitted_answer(answer, calls, clean_users_table):
    user, track = await _create_track_and_user()
    sid = await _add_session_with_turn(track.id, user.id)
    async with SessionFactory() as db:
        await db.execute(
            update(SessionTurn).where(SessionTurn.session_id == sid).values(answer=answer)
        )
        await db.commit()
    assert (await process(sid))["progression"]["strict_completed"] == 0


async def test_failure_saves_neither_ready_report_nor_credit(monkeypatch, calls, clean_users_table):
    user, track = await _create_track_and_user()
    sid = await _add_session_with_turn(track.id, user.id)

    async def crash(*args, **kwargs):
        raise RuntimeError("interrupted projection")

    with monkeypatch.context() as patch:
        patch.setattr(service, "apply_progression", crash)
        with pytest.raises(RuntimeError, match="interrupted"):
            await process(sid)
    async with SessionFactory() as db:
        assert not await db.scalar(
            select(func.count()).select_from(FeedbackReport).where(FeedbackReport.status == "ready")
        )
    assert (await process(sid))["progression"]["strict_completed"] == 1


def test_coached_and_unassessed_answers_are_not_independent_performance():
    rows = [
        {"coverage": "none", "assisted": True},
        {"coverage": "good", "assessed": False},
        {"coverage": "unknown"},
        None,
    ]
    assert service.overall_score_from_content({"question_assessments": rows}) is None
    rows.append({"coverage": "excellent"})
    assert service.overall_score_from_content({"question_assessments": rows}) == 100
