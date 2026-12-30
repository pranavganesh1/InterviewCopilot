"""Focused unit tests for practice export fields, ordering, redactions, and rate limiting."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.dialects import postgresql

from app.api.deps import get_current_user
from app.api.v1 import auth as auth_router
from app.core.errors import register_exception_handlers
from app.db.sqlalchemy import get_db
from app.limits import LimitScope, PolicyName, RateLimitDecision, get_policy, window_key
from app.services.practice_export import practice_export


class _MappingsResult:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def mappings(self) -> list[dict]:
        return self._rows


class _CapturingDb:
    def __init__(self, responses: list[list[dict]]):
        self.queries: list[str] = []
        self._responses = list(responses)

    async def execute(self, query):
        compiled = str(query.compile(dialect=postgresql.dialect()))
        self.queries.append(compiled)
        return _MappingsResult(self._responses.pop(0))


@pytest.mark.pure
@pytest.mark.asyncio
async def test_practice_export_includes_expected_fields_order_and_redactions():
    now = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
    uid = uuid.uuid4()
    tid = uuid.uuid4()
    sid = uuid.uuid4()
    user = SimpleNamespace(
        id=uid,
        name="Ada",
        email="ada@example.com",
        professional_title="Staff Engineer",
        introduction="Builds systems",
        skills=["python"],
        education="BS",
        google_sub="secret-sub",
        token_version=3,
        is_paid=True,
        onboarding_access="full",
    )
    db = _CapturingDb(
        responses=[
            [{"category": "project", "title": "Engine", "details": "x", "source": "resume"}],
            [
                {
                    "id": tid,
                    "track_type": "role",
                    "subject": "Backend",
                    "company": "Acme",
                    "jd_text": "Python",
                    "status": "active",
                    "archived_at": now,
                }
            ],
            [
                {
                    "id": sid,
                    "track_id": tid,
                    "mode": "strict",
                    "status": "completed",
                    "created_at": now,
                    "completed_at": now,
                }
            ],
            [
                {
                    "session_id": sid,
                    "turn_index": 0,
                    "question_area": "Databases",
                    "question_type": "open",
                    "question": "Explain MVCC",
                    "answer": "Snapshots",
                    "assisted": False,
                    "asked_at": now,
                    "answered_at": now,
                }
            ],
        ]
    )

    payload = await practice_export(db, user)

    assert set(payload["profile"]) == {
        "name",
        "email",
        "professional_title",
        "introduction",
        "skills",
        "education",
    }
    assert payload["tracks"][0]["archived_at"] == now
    assert payload["turns"][0]["asked_at"] == now
    assert payload["turns"][0]["answered_at"] == now
    assert payload["turns"][0]["question_area"] == "Databases"
    assert payload["turns"][0]["question_type"] == "open"

    tracks_sql = db.queries[1]
    assert "tracks.archived_at" in tracks_sql
    assert "ORDER BY tracks.created_at, tracks.id" in tracks_sql

    turns_sql = db.queries[3]
    for col in (
        "session_turns.asked_at",
        "session_turns.answered_at",
        "session_turns.question_area",
        "session_turns.question_type",
    ):
        assert col in turns_sql

    combined = "\n".join(db.queries)
    for forbidden in (
        "google_sub",
        "token_version",
        "is_paid",
        "onboarding_access",
        "integrity",
        "interviewer_notes",
        "evaluation_detail",
        "hire_signal",
        "question_plan",
    ):
        assert forbidden not in combined
        assert forbidden not in str(payload)


@pytest.mark.pure
@pytest.mark.asyncio
async def test_export_route_enforces_rate_limit(monkeypatch):
    uid = uuid.uuid4()
    user = SimpleNamespace(
        id=uid,
        name="Ada",
        email="ada@example.com",
        professional_title=None,
        introduction=None,
        skills=[],
        education=None,
    )
    policy = get_policy(PolicyName.PRACTICE_EXPORT)
    counts: dict[str, int] = {}

    async def fake_incr_window(_mongo, key, *, limit, window_seconds):
        del window_seconds
        count = counts.get(key, 0) + 1
        counts[key] = count
        allowed = count <= limit
        return RateLimitDecision(
            allowed=allowed,
            limit=limit,
            count=count,
            remaining=max(0, limit - count),
            retry_after=0 if allowed else 42,
            reset_after=60,
        )

    monkeypatch.setattr("app.limits._dependency.incr_window", fake_incr_window)

    app = FastAPI()
    register_exception_handlers(app)
    app.state.mongo_db = object()
    app.include_router(auth_router.router, prefix="/api/v1")

    async def _user():
        return user

    async def _db():
        yield _CapturingDb(responses=[[], [], [], []])

    app.dependency_overrides[get_current_user] = _user
    app.dependency_overrides[get_db] = _db

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        for _ in range(policy.limit):
            resp = await client.get("/api/v1/auth/me/export")
            assert resp.status_code == 200
            assert "no-store" in resp.headers["cache-control"]
            assert resp.headers["content-disposition"] == 'attachment; filename="practice.json"'
        limited = await client.get("/api/v1/auth/me/export")

    assert limited.status_code == 429
    assert limited.headers["retry-after"] == "42"
    assert limited.json()["code"] == "rate_limited"
    assert window_key(PolicyName.PRACTICE_EXPORT, LimitScope.USER, str(uid)) in counts
