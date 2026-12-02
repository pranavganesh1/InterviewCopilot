"""System-quality metrics from one seeded day of events and traces."""

from datetime import UTC, date, datetime

from mongomock_motor import AsyncMongoMockClient

from app.analytics import consume_batch, quality_rows, rollup_day
from app.db.sqlalchemy import SessionFactory
from tests.analytics.test_rollup import _values

DAY = date(2099, 8, 1)


def _trace(**extra) -> dict:
    return {
        "created_at": datetime(2099, 8, 1, 12, tzinfo=UTC),
        "alias": "interview-chat",
        "profile": "default",
        "ladder_level": "direct",
        "move_final": "deepen",
        "concept_added": False,
        "concept_updates": [],
        **extra,
    }


def test_each_quality_metric():
    events = [
        {"name": "session_started", "props": {}},
        {"name": "session_started", "props": {}},
        {
            "name": "session_completed",
            "props": {"verdict": "hire", "bar_coverage": 0.8},
        },
        {
            "name": "session_completed",
            "props": {"verdict": "no_hire", "bar_coverage": 0.2},
        },
        {"name": "session_aborted", "props": {}},
        {"name": "question_served", "props": {"source": "llm"}},
        {"name": "question_served", "props": {"source": "bank"}},
        {"name": "report_generated", "props": {"latency_ms": 100}},
        {"name": "report_generated", "props": {"latency_ms": 300}},
        {"name": "incident_opened", "props": {"module": "gateway"}},
        {"name": "incident_opened", "props": {"module": "gateway"}},
        {"name": "incident_opened", "props": {"module": "nats"}},
        {"name": "onboarding_deep_dive_item", "props": {"status": "started"}},
        {"name": "onboarding_deep_dive_item", "props": {"status": "completed"}},
    ]
    traces = [
        _trace(
            concept_updates=[{"vague": True, "coverage": "excellent"}],
            policy_changes=["question_rewritten"],
        ),
        _trace(
            concept_updates=[{"vague": True, "coverage": "none"}],
            ladder_level="deterministic_fallback",
            move_final="switch",
            concept_added=True,
        ),
    ]
    values = {(metric, dim): value for metric, dim, value in quality_rows(events, traces)}
    assert values[("vague_acceptance_rate", "interview-chat|default")] == 0.5
    assert values[("repair_rate", "")] == 0.5
    assert values[("fallback_rate", "deterministic_fallback")] == 0.5
    assert values[("question_source_share", "llm")] == 0.5
    assert values[("drift_share", "switch")] == 0.5
    assert values[("dynamic_concept_rate", "")] == 0.5
    assert values[("completion_rate", "")] == 1
    assert values[("abort_rate", "")] == 0.5
    assert values[("report_latency_p50_ms", "")] == 200
    assert values[("report_latency_p95_ms", "")] == 290
    assert values[("incident_rate", "gateway")] == 2 / 3
    assert values[("verdict_share", "hire")] == 0.5
    assert values[("avg_bar_coverage", "")] == 0.5
    assert values[("deep_dive_completion_rate", "")] == 0.5


async def test_rollup_persists_quality_rows(clean_users_table):
    import json

    mongo = AsyncMongoMockClient()["quality"]
    body = {
        "v": 1,
        "name": "session_started",
        "ts": datetime(2099, 8, 1, 15, tzinfo=UTC).isoformat(),
        "user_id": "u",
        "props": {},
    }
    await consume_batch([json.dumps(body).encode()], mongo)
    await mongo.interview_traces.insert_one(
        _trace(concept_updates=[{"vague": True, "coverage": "good"}])
    )
    async with SessionFactory() as db:
        written = await rollup_day(DAY, mongo, db)
    assert written > 0
    values = await _values(DAY)
    assert values[("vague_acceptance_rate", "interview-chat|default")] == 1
    assert values[("completion_rate", "")] == 0
