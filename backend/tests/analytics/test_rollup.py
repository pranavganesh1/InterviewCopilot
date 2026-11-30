"""Daily rollup is idempotent and reports latency percentiles."""

import json
from datetime import UTC, date, datetime

from mongomock_motor import AsyncMongoMockClient
from sqlalchemy import select

from app.analytics import consume_batch, rollup_day
from app.db.sqlalchemy import SessionFactory
from app.models.analytics import AnalyticsDaily

DAY = date(2099, 6, 1)


def _event(name: str, **props) -> bytes:
    return json.dumps(
        {
            "v": 1,
            "name": name,
            "ts": datetime(2099, 6, 1, 15, 0, tzinfo=UTC).isoformat(),
            "user_id": "u",
            "props": props,
        }
    ).encode()


async def _values(day: date) -> dict[tuple[str, str], float]:
    async with SessionFactory() as db:
        rows = (
            (await db.execute(select(AnalyticsDaily).where(AnalyticsDaily.day == day)))
            .scalars()
            .all()
        )
    return {(row.metric, row.dimension): row.value for row in rows}


async def test_rollup_idempotent(clean_users_table):
    db_mongo = AsyncMongoMockClient()["analytics_roll"]
    await consume_batch(
        [
            _event("session_started"),
            _event("session_completed"),
            _event("session_aborted"),
            _event("incident_opened"),
            _event("question_served", source="bank"),
        ],
        db_mongo,
    )
    async with SessionFactory() as db:
        first = await rollup_day(DAY, db_mongo, db)
        second = await rollup_day(DAY, db_mongo, db)
    assert first == second
    values = await _values(DAY)
    assert values[("sessions_started", "")] == 1
    assert values[("sessions_completed", "")] == 1
    assert values[("sessions_aborted", "")] == 1
    assert values[("incidents_opened", "")] == 1
    assert values[("question_source_count", "bank")] == 1


async def test_rollup_latency_percentiles(clean_users_table):
    db_mongo = AsyncMongoMockClient()["analytics_latency"]
    latencies = list(range(100, 1001, 100))
    await consume_batch(
        [_event("turn_answered", latency_ms=ms, model="interview-chat") for ms in latencies],
        db_mongo,
    )
    async with SessionFactory() as db:
        await rollup_day(DAY, db_mongo, db)
    values = await _values(DAY)
    assert values[("turns_answered", "")] == 10
    assert abs(values[("turn_latency_p50_ms", "interview-chat")] - 550) <= 50
    assert values[("turn_latency_p95_ms", "interview-chat")] >= 900
