"""Task 10: bounded, paged and cached admin analytics.

These tests pin the performance contract independently of the implementation:
queries are bounded, the date filter precedes aggregation, and repeated summary
requests reuse a short-lived cache.
"""

import uuid
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.api.deps import get_request_mongo, require_admin
from app.db.sqlalchemy import SessionFactory, get_db
from app.main import create_app
from app.models.user import User
from app.services import admin_query, admin_service


@pytest.fixture(autouse=True)
def _fresh_admin_cache():
    """Never let one test's cached analytics leak into another."""
    admin_query.clear_cache()
    yield
    admin_query.clear_cache()


def _mongo_spy(*, llm_rows=None, user_rows=None):
    """A minimal Motor-shaped spy: no real network, records pipeline usage."""

    async def _empty_list(*_args, **_kwargs):
        return []

    async def _rows_list(*_args, **_kwargs):
        return list(llm_rows or [])

    async def _user_rows_list(*_args, **_kwargs):
        return list(user_rows or [])

    coll = SimpleNamespace(
        aggregate=MagicMock(
            side_effect=lambda *_a, **_k: SimpleNamespace(
                to_list=AsyncMock(side_effect=_rows_list),
            )
        ),
        create_index=AsyncMock(return_value="index_name"),
        find=MagicMock(side_effect=AssertionError("admin analytics must not use find()")),
    )
    db = SimpleNamespace(llm_call_logs=coll, name=f"spy-{uuid.uuid4()}")
    return db, coll


def _sql_spy(counts=(0, 0, 0, 0, 0)):
    values = iter(counts)

    class _Result:
        def scalar_one(self):
            return next(values)

        def scalars(self):
            return self

        def all(self):
            return []

    db = MagicMock()
    db.execute = AsyncMock(return_value=_Result())
    return db


@pytest.mark.asyncio
async def test_admin_users_pagination(clean_users_table):
    """Page through /admin/users with a cursor; omitting params keeps the list shape."""
    async with SessionFactory() as session:
        base = datetime(2026, 1, 1, tzinfo=UTC)
        for i in range(3):
            session.add(
                User(
                    google_sub=f"sub-perf-{i}-{uuid.uuid4()}",
                    email=f"perf-{i}-{uuid.uuid4()}@example.com",
                    created_at=base + timedelta(days=i),
                )
            )
        await session.commit()

    mongo_db, _coll = _mongo_spy()
    async with SessionFactory() as db:
        legacy = await admin_service.users_rollup(db, mongo_db)
        first = await admin_service.users_rollup(db, mongo_db, limit=2)
        assert isinstance(legacy, list)
        assert len(legacy) == 3
        assert isinstance(first, dict)
        assert len(first["items"]) == 2
        assert first["has_more"] is True
        assert first["limit"] == 2
        assert isinstance(first["next_cursor"], str)

        second = await admin_service.users_rollup(
            db, mongo_db, limit=2, cursor=first["next_cursor"]
        )
        assert len(second["items"]) == 1
        assert second["has_more"] is False
        assert {u["id"] for u in first["items"]}.isdisjoint({u["id"] for u in second["items"]})

        page = await admin_service.users_rollup(db, mongo_db, limit=500)
        assert page["limit"] == admin_query.MAX_PAGE_SIZE


@pytest.mark.asyncio
async def test_admin_users_endpoint_passes_pagination_params(monkeypatch):
    """The router forwards limit/cursor as parsed query parameters."""
    seen = {}

    async def fake_rollup(db, mongo, *, limit=None, cursor=None):
        seen.update(limit=limit, cursor=cursor)
        return {"items": [], "next_cursor": None, "has_more": False, "limit": limit}

    monkeypatch.setattr(admin_service, "users_rollup", fake_rollup)

    async def _admin():
        return SimpleNamespace(email="admin@example.com", id=uuid.uuid4())

    async def _db():
        yield MagicMock()

    app = create_app()
    app.dependency_overrides[require_admin] = _admin
    app.dependency_overrides[get_db] = _db
    app.dependency_overrides[get_request_mongo] = lambda: MagicMock()

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/v1/admin/users?limit=2&cursor=abc")

    assert resp.status_code == 200
    assert seen == {"limit": 2, "cursor": "abc"}


@pytest.mark.asyncio
async def test_admin_overview_cache_hit(monkeypatch):
    """Identical filter windows hit the 30s cache; a different window recomputes."""
    calls = []

    async def fake_compute(db, mongo, *, days, page):
        calls.append((days, page))
        return {"users": 1, "by_day": [{"day": "2026-01-01"}], "by_model": []}

    monkeypatch.setattr(admin_service, "_compute_overview", fake_compute)
    db, mongo = object(), object()

    first = await admin_service.overview(db, mongo)
    second = await admin_service.overview(db, mongo)
    assert first == second
    assert len(calls) == 1

    await admin_service.overview(db, mongo, days=7)
    assert len(calls) == 2

    # Same filter window after the TTL bucket rolls over must recompute.
    buckets = iter([0, 1])
    monkeypatch.setattr(admin_service, "_cache_bucket", lambda: next(buckets))
    admin_query.clear_cache()
    await admin_service.overview(db, mongo)
    await admin_service.overview(db, mongo)
    assert len(calls) == 4


@pytest.mark.asyncio
async def test_admin_overview_query_count_bounded():
    """One overview request issues a fixed, small number of SQL/Mongo queries."""
    mongo_db, _coll = _mongo_spy()
    db = _sql_spy()

    result = await admin_service.overview(db, mongo_db)
    assert result["by_day"] == []
    assert db.execute.await_count <= 6
    assert _coll.aggregate.call_count <= 4


@pytest.mark.asyncio
async def test_date_filter_is_applied_before_aggregation():
    """Every aggregation $matches on created_at first, caps docs and never find()s."""
    mongo_db, coll = _mongo_spy()
    db = _sql_spy()

    await admin_service.overview(db, mongo_db)
    pipelines = [call.args[0] for call in coll.aggregate.call_args_list]
    assert len(pipelines) >= 3
    for pipeline in pipelines:
        assert next(iter(pipeline[0])) == "$match"
        assert "created_at" in pipeline[0]["$match"]
        assert any("$limit" in stage for stage in pipeline)
    coll.find.assert_not_called()


@pytest.mark.asyncio
async def test_overview_endpoint_401_without_admin_cookie():
    """Unchanged auth contract while adding optional pagination params."""
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        resp = await client.get("/api/v1/admin/overview?limit=2&cursor=abc")
    assert resp.status_code == 401
