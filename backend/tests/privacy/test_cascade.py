"""Cross-store deletion with a fake Qdrant and an in-memory Mongo."""

import uuid

import pytest

from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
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

    async def update_one(self, filt, update, *, upsert=False):
        if upsert and not any(_match(doc, filt) for doc in self.docs):
            await self.insert_one({**filt, **update.get("$setOnInsert", {})})
        await self.update_many(filt, update)

    async def options(self):
        return {}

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

    def close(self):
        pass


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
    from types import SimpleNamespace

    calls: list[tuple[str, dict]] = []

    async def record(collection, filters):
        calls.append((collection, filters))

    async def store():
        return SimpleNamespace(delete_where=record)

    monkeypatch.setattr("app.privacy._cascade.get_store", store)
    monkeypatch.setattr("app.privacy._cascade.delete_where", record)
    with override_for_tests(qdrant_retrieval=True):
        yield calls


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
    from app.services import readiness

    user_id, track_id, session_id = await _user()
    mongo = FakeMongo()
    other = str(uuid.uuid4())
    personal_data = [
        mongo.onboarding_conversations,
        mongo.deep_dive_prompts,
        mongo.deep_dive_runs,
        mongo.coach_contexts,
        mongo.readiness_cache,
        mongo.idempotency_keys,
        mongo.usage_daily,
    ]
    for collection in personal_data:
        await collection.insert_one({"user_id": str(user_id), "text": "erase"})
        await collection.insert_one({"user_id": other, "text": "keep"})
    await readiness._cache_set(None, str(user_id), "resume", {"items": ["erase"]})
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
    for collection in personal_data:
        assert [r["user_id"] for r in collection.docs] == [other]
    assert await readiness._cache_get(None, str(user_id), "resume") is None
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

    from types import SimpleNamespace

    async def store():
        return SimpleNamespace(delete_where=watch)

    monkeypatch.setattr("app.privacy._cascade.get_store", store)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, FakeMongo(), user_id, s3=FakeS3(user_id))
    assert report.aborted_sessions == 1
    assert seen["status"] == "aborted"


@pytest.mark.asyncio
async def test_partial_failure_queued_and_healed(clean_users_table, monkeypatch, vectors):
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

    from types import SimpleNamespace

    async def store():
        return SimpleNamespace(delete_where=flaky)

    monkeypatch.setattr("app.privacy._cascade.get_store", store)
    s3 = FakeS3(user_id)
    monkeypatch.setattr("app.privacy._cascade.get_s3_client", lambda: s3)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, mongo, user_id, s3=s3)
    assert report.queued is True
    assert mongo.deletion_requests.docs[0]["status"] == "pending"
    async with SessionFactory() as db:
        healed = await heal_pending_deletions(db, mongo)
    assert healed == 1
    assert not s3.objects
    assert mongo.deletion_requests.docs[0]["status"] == "healed"
    async with SessionFactory() as db:
        assert await db.get(User, user_id) is None


async def test_storage_failure_stays_pending_until_verified(
    monkeypatch, clean_users_table, vectors
):
    monkeypatch.setenv("RESILIENCE_DB_WRITE_MAX_ATTEMPTS", "1")

    async def quiet(*_args, **_kwargs):
        pass

    monkeypatch.setattr("app.resilience._runner.record_incident", quiet)
    monkeypatch.setattr("app.privacy._cascade.record_incident", quiet)
    user_id, _, _ = await _user()
    mongo = FakeMongo()
    s3 = FakeS3(user_id)
    real_delete = s3.delete_object

    def unavailable():
        raise RuntimeError("sensitive-name.pdf")

    monkeypatch.setattr("app.privacy._cascade.get_s3_client", unavailable)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, mongo, user_id)
        assert report.queued and not report.s3 and not report.postgres
        assert "sensitive-name" not in str(report.errors)
        assert await heal_pending_deletions(db, mongo) == 0
        assert len(mongo.deletion_requests.docs) == 1
        assert mongo.deletion_requests.docs[0]["status"] == "pending"
        assert await db.get(User, user_id) is not None
        monkeypatch.setattr("app.privacy._cascade.get_s3_client", lambda: s3)
        monkeypatch.setattr(s3, "delete_object", lambda **kwargs: None)
        assert await heal_pending_deletions(db, mongo) == 0
        assert mongo.deletion_requests.docs[0]["status"] == "pending"
        monkeypatch.setattr(s3, "delete_object", real_delete)
        assert await heal_pending_deletions(db, mongo) == 1
        assert await heal_pending_deletions(db, mongo) == 0
        assert mongo.deletion_requests.docs[0]["status"] == "healed"
        assert await db.get(User, user_id) is None
        assert s3.objects == {}


@pytest.mark.pure
def test_s3_pagination_keeps_other_candidates_files():
    from app.privacy import erase_resume_objects

    uid = str(uuid.uuid4())
    other = f"{uuid.uuid4()}/resume.pdf"

    class Pages(FakeS3):
        def list_objects_v2(self, Bucket, Prefix, ContinuationToken=None):
            keys = sorted(key for key in self.objects if key.startswith(Prefix))
            if ContinuationToken:
                keys = [k for k in keys if k > ContinuationToken]
            page = {"Contents": [{"Key": key} for key in keys[:1]], "IsTruncated": len(keys) > 1}
            if len(keys) > 1:
                page["NextContinuationToken"] = keys[0]
            return page

    s3 = Pages(uid)
    s3.objects[other] = b"keep"
    s3.objects[f"{uid}/new.pdf"] = b"new"
    erase_resume_objects(s3, uid)
    assert s3.objects == {other: b"keep"}
    assert len(s3.deleted) == 2


@pytest.mark.pure
def test_s3_rejects_invalid_page_and_foreign_key():
    from app.privacy import erase_resume_objects

    uid = str(uuid.uuid4())
    s3 = FakeS3(uid)
    for page in (
        {"IsTruncated": True, "Contents": []},
        {"Contents": [{"Key": f"{uuid.uuid4()}/resume.pdf"}]},
        {},
    ):
        s3.list_objects_v2 = lambda page=page, **kwargs: page
        with pytest.raises(ValueError):
            erase_resume_objects(s3, uid)
    assert not s3.deleted


async def test_queue_unavailable_cannot_report_success(clean_users_table, vectors):
    user_id, _, sid = await _user()
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, None, user_id, s3=FakeS3(user_id))
        assert report.errors and not report.queued
        assert not report.postgres
        assert (await db.get(InterviewSession, sid)).status == "in_progress"


async def test_enabled_vectors_unreachable_stays_pending(monkeypatch, clean_users_table, vectors):
    from app.retrieval import NullStore

    async def unavailable():
        return NullStore()

    async def quiet(*_args, **_kwargs):
        pass

    monkeypatch.setattr("app.resilience._runner.record_incident", quiet)
    monkeypatch.setattr("app.privacy._cascade.record_incident", quiet)
    monkeypatch.setattr("app.privacy._cascade.get_store", unavailable)
    user_id, _, _ = await _user()
    async with SessionFactory() as db:
        result = await delete_user_everywhere(db, FakeMongo(), user_id, s3=FakeS3(user_id))
        assert result.queued and not result.qdrant and not result.postgres
        assert await db.get(User, user_id) is not None
