"""Cross-store deletion with a fake Qdrant and an in-memory Mongo."""

import uuid

import pytest

from app.db.sqlalchemy import SessionFactory
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User
from app.models.vault import VaultItem
from app.privacy import (
    delete_user_everywhere,
    delete_vault_item_everywhere,
    heal_pending_deletions,
)


class _Cursor:
    def __init__(self, docs):
        self.docs = docs

    async def to_list(self, length=20):
        return list(self.docs)[:length]


class _Coll:
    def __init__(self):
        self.docs: list[dict] = []

    async def insert_one(self, doc):
        stored = dict(doc)
        stored.setdefault("_id", uuid.uuid4().hex)
        self.docs.append(stored)

    async def delete_many(self, filt):
        self.docs = [doc for doc in self.docs if not _match(doc, filt)]

    async def update_many(self, filt, update):
        for doc in self.docs:
            if not _match(doc, filt):
                continue
            doc.update(update.get("$set") or {})
            for key in update.get("$unset") or {}:
                doc.pop(key, None)

    def find(self, filt=None):
        return _Cursor([doc for doc in self.docs if _match(doc, filt or {})])


class FakeMongo:
    def __init__(self):
        self._cols: dict[str, _Coll] = {}

    def __getattr__(self, name):
        return self._cols.setdefault(name, _Coll())


class FakeS3:
    def __init__(self, user_id):
        self.objects = {f"{user_id}/resume.pdf": b"pdf"}
        self.deleted: list[str] = []

    def list_objects_v2(self, Bucket, Prefix):
        del Bucket
        return {"Contents": [{"Key": key} for key in self.objects if key.startswith(Prefix)]}

    def delete_object(self, Bucket, Key):
        del Bucket
        self.deleted.append(Key)
        self.objects.pop(Key, None)


def _match(doc, filt) -> bool:
    for key, value in filt.items():
        if isinstance(value, dict) and "$in" in value:
            if doc.get(key) not in value["$in"]:
                return False
        elif doc.get(key) != value:
            return False
    return True


@pytest.fixture
def vectors(monkeypatch):
    calls: list[tuple[str, dict]] = []

    async def record(collection, filters):
        calls.append((collection, filters))

    monkeypatch.setattr("app.privacy._cascade.delete_where", record)
    return calls


async def _user():
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"p-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.flush()
        track = Track(user_id=user.id, track_type="topic", subject="Backend", brief_status="ready")
        db.add(track)
        await db.flush()
        session = InterviewSession(user_id=user.id, track_id=track.id, status="in_progress")
        db.add(session)
        await db.commit()
        return user.id, track.id, session.id


@pytest.mark.asyncio
async def test_user_delete_removes_all_stores(clean_users_table, vectors):
    user_id, track_id, session_id = await _user()
    mongo = FakeMongo()
    await mongo.conversations.insert_one({"user_id": str(user_id), "text": "hi"})
    await mongo.analytics_events.insert_one({"user_id": str(user_id), "name": "turn"})
    await mongo.llm_call_logs.insert_one({"user_id": str(user_id), "alias": "interview-chat"})
    await mongo.interview_traces.insert_one({"session_id": str(session_id), "move": "deepen"})
    s3 = FakeS3(user_id)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, mongo, user_id, s3=s3)
    assert report.errors == []
    assert report.aborted_sessions == 1
    assert report.postgres and report.qdrant and report.mongo and report.s3
    assert ("vault_items", {"user_id": str(user_id)}) in vectors
    assert ("concepts", {"track_id": str(track_id)}) in vectors
    assert mongo.conversations.docs == []
    assert mongo.interview_traces.docs == []
    assert mongo.analytics_events.docs[0]["user_id"] is None
    assert "user_id" not in mongo.llm_call_logs.docs[0]
    assert s3.deleted == [f"{user_id}/resume.pdf"]
    async with SessionFactory() as db:
        assert await db.get(User, user_id) is None


@pytest.mark.asyncio
async def test_vault_item_delete_removes_vector(clean_users_table, vectors):
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"v-{uuid.uuid4()}@example.com")
        db.add(user)
        await db.flush()
        item = VaultItem(user_id=user.id, category="project", title="Robot")
        db.add(item)
        await db.commit()
        user_id, item_id = user.id, item.id
    async with SessionFactory() as db:
        assert await delete_vault_item_everywhere(db, user_id, item_id) is True
    assert vectors == [("vault_items", {"user_id": str(user_id), "doc_id": str(item_id)})]
    async with SessionFactory() as db:
        assert await db.get(VaultItem, item_id) is None


@pytest.mark.asyncio
async def test_inflight_session_aborted(clean_users_table, vectors, monkeypatch):
    user_id, _track_id, session_id = await _user()
    seen = {}

    async def watch(collection, filters):
        del collection, filters
        async with SessionFactory() as db:
            row = await db.get(InterviewSession, session_id)
            seen["status"] = None if row is None else row.status

    monkeypatch.setattr("app.privacy._cascade.delete_where", watch)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, FakeMongo(), user_id, s3=FakeS3(user_id))
    assert report.aborted_sessions == 1
    assert seen["status"] == "aborted"


@pytest.mark.asyncio
async def test_partial_failure_queued_and_healed(clean_users_table, monkeypatch):
    monkeypatch.setenv("RESILIENCE_DB_WRITE_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_DB_WRITE_BASE_DELAY_S", "0")

    async def _sleep(_seconds):
        return None

    async def _quiet(*_args, **_kwargs):
        return None

    monkeypatch.setattr("app.resilience._runner.sleeper", _sleep)
    monkeypatch.setattr("app.resilience._runner.record_incident", _quiet)
    monkeypatch.setattr("app.privacy._cascade.record_incident", _quiet)
    user_id, _track_id, _session_id = await _user()
    mongo = FakeMongo()
    calls = {"n": 0}

    async def flaky(collection, filters):
        del collection, filters
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("qdrant down")

    monkeypatch.setattr("app.privacy._cascade.delete_where", flaky)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, mongo, user_id, s3=FakeS3(user_id))
    assert report.queued is True
    assert mongo.deletion_requests.docs[0]["status"] == "pending"
    async with SessionFactory() as db:
        healed = await heal_pending_deletions(db, mongo)
    assert healed == 1
    assert mongo.deletion_requests.docs[0]["status"] == "healed"
    async with SessionFactory() as db:
        assert await db.get(User, user_id) is None
