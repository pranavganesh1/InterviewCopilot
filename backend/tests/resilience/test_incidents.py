"""Incident rows collapse by fingerprint and reopen after resolve."""

import pytest

from app.db.mongo import get_mongo_db
from app.resilience.incidents import list_incidents, record, resolve_matching, summary
from app.resilience.incidents.contracts import COLLECTION

pytestmark = pytest.mark.asyncio


async def _wipe() -> None:
    await get_mongo_db()[COLLECTION].delete_many({})


async def test_record_dedupes_by_fingerprint():
    await _wipe()
    for index in range(1000):
        await record(
            "INTERVIEW_TURN",
            "interview",
            "timeout",
            entity={"session_id": str(index)},
            error=TimeoutError("upstream"),
            exhausted=False,
        )
    rows = await list_incidents(module="interview")
    assert len(rows) == 1
    assert rows[0].count == 1000
    assert rows[0].fingerprint
    assert len(rows[0].sample_error) <= 500


async def test_resolve_matching_auto_resolves():
    await _wipe()
    await record(
        "INTERVIEW_TURN",
        "interview",
        "timeout",
        entity={"session_id": "s1"},
        error=TimeoutError("upstream"),
        exhausted=True,
    )
    changed = await resolve_matching("INTERVIEW_TURN", "interview")
    assert changed == 1
    rows = await list_incidents(status="auto_resolved", module="interview")
    assert len(rows) == 1
    assert rows[0].status == "auto_resolved"


async def test_new_incident_after_resolve_creates_new_doc():
    await _wipe()
    await record(
        "ASSISTANCE",
        "assist",
        "timeout",
        entity={"session_id": "s1"},
        error=TimeoutError("upstream"),
        exhausted=False,
    )
    await resolve_matching("ASSISTANCE", "assist")
    await record(
        "ASSISTANCE",
        "assist",
        "timeout",
        entity={"session_id": "s2"},
        error=TimeoutError("again"),
        exhausted=False,
    )
    rows = await list_incidents(module="assist")
    assert len(rows) == 2
    assert {row.status for row in rows} == {"open", "auto_resolved"}


async def test_sample_error_redacts_email():
    await _wipe()
    await record(
        "ONBOARDING_TURN",
        "onboarding",
        "upstream_5xx",
        entity={"user_id": "u1"},
        error=RuntimeError("failed for coach@example.com"),
        exhausted=False,
    )
    rows = await list_incidents(module="onboarding")
    assert len(rows) == 1
    assert "coach@example.com" not in rows[0].sample_error
    assert "RuntimeError" in rows[0].sample_error
    assert "[redacted]" in rows[0].sample_error


async def test_summary_counts():
    await _wipe()
    await record(
        "EMBEDDING",
        "retrieval",
        "connection",
        entity=None,
        error=ConnectionError("down"),
        exhausted=False,
    )
    await record(
        "S3_UPLOAD",
        "resume",
        "timeout",
        entity=None,
        error=TimeoutError("slow"),
        exhausted=True,
    )
    counts = await summary()
    assert counts["open"] == 1
    assert counts["exhausted"] == 1
    assert counts["by_module"]["retrieval"] == 1
    assert counts["by_module"]["resume"] == 1
