import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.services import track_service


class _ScalarResult:
    def __init__(self, items):
        self._items = items

    def all(self):
        return self._items


class _Result:
    def __init__(self, *, scalars=None, rows=None):
        self._scalars = scalars
        self._rows = rows

    def scalars(self):
        return _ScalarResult(self._scalars or [])

    def all(self):
        return self._rows or []


class _FakeAsyncSession:
    def __init__(self, tracks, version_rows):
        self.tracks = tracks
        self.version_rows = version_rows
        self.calls = 0

    async def execute(self, _stmt):
        self.calls += 1
        if self.calls == 1:
            return _Result(scalars=self.tracks)
        return _Result(rows=self.version_rows)


@pytest.mark.asyncio
async def test_list_tracks_batches_brief_version_lookup():
    now = datetime.now(UTC)
    user = SimpleNamespace(id=uuid.uuid4())
    t1, t2, t3 = (
        SimpleNamespace(
            id=uuid.uuid4(),
            track_type="topic",
            subject="Concurrency",
            company=None,
            status="active",
            brief_status="ready",
            graph_status="ready",
            archived_at=None,
            created_at=now,
        ),
        SimpleNamespace(
            id=uuid.uuid4(),
            track_type="role",
            subject="Backend Engineer",
            company=None,
            status="active",
            brief_status="ready",
            graph_status="ready",
            archived_at=None,
            created_at=now,
        ),
        SimpleNamespace(
            id=uuid.uuid4(),
            track_type="topic",
            subject="SQL",
            company=None,
            status="active",
            brief_status="authoring",
            graph_status="none",
            archived_at=None,
            created_at=now,
        ),
    )
    db = _FakeAsyncSession([t1, t2, t3], [(t1.id, 2), (t2.id, 1)])

    result = await track_service.list_tracks(db, user)

    assert db.calls == 2
    assert [row["brief_version"] for row in result] == [2, 1, 0]


@pytest.mark.asyncio
async def test_list_tracks_empty_skips_brief_query():
    user = SimpleNamespace(id=uuid.uuid4())
    db = _FakeAsyncSession([], [])

    result = await track_service.list_tracks(db, user)

    assert result == []
    assert db.calls == 1
