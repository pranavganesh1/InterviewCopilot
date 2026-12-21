"""Opt-in synthetic feedback load rehearsal. Pass tests/feedback_load.py to verify.py."""

import asyncio
import math
import time

import pytest
from sqlalchemy import select

from app.db.sqlalchemy import SessionFactory
from app.models.feedback import FeedbackReport, ProgressionState
from app.services import feedback_service
from tests.test_progression_replay import process
from tests.test_progression_unlock import (
    _add_session_with_turn,
    _create_track_and_user,
    _strong_report,
)


@pytest.mark.parametrize("count", [10, 25])
async def test_feedback_burst(clean_users_table, monkeypatch, count):
    async def grade(**kwargs):
        await asyncio.sleep(0.05)
        return _strong_report()

    monkeypatch.setattr(feedback_service, "run_feedback_agent", grade)
    expected = {}
    for _ in range(count):
        user, track = await _create_track_and_user()
        sid = await _add_session_with_turn(track.id, user.id)
        expected[sid] = (user.id, track.id)

    async def finish(sid):
        start = time.perf_counter()
        await process(sid)
        return time.perf_counter() - start

    times = sorted(await asyncio.gather(*(finish(sid) for sid in expected)))
    async with SessionFactory() as db:
        reports = (await db.scalars(select(FeedbackReport))).all()
        assert len(reports) == count
        assert {r.session_id: (r.user_id, r.track_id) for r in reports} == expected
        states = (await db.scalars(select(ProgressionState))).all()
        assert {s.track_id: s.strict_completed for s in states} == {
            tid: 1 for _, tid in expected.values()
        }
        for sid, (uid, _) in expected.items():
            other = next(owner for owner, _ in expected.values() if owner != uid)
            assert await feedback_service.get_report_for_session(db, other, sid) is None

    print(
        f"BURST users={count} p50={times[math.ceil(count * 0.5) - 1]:.3f}s "
        f"p95={times[math.ceil(count * 0.95) - 1]:.3f}s"
    )
