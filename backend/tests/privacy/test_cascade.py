"""Cross-store deletion with a fake Qdrant and an in-memory Mongo."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from botocore.exceptions import ClientError

from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.models.interview import InterviewSession
from app.models.track import Track
from app.models.user import User
from app.models.vault import VaultItem
from app.privacy import (
    DeletionReport,
    delete_user_everywhere,
    delete_vault_item_everywhere,
    heal_pending_deletions,
)


def _sort_value(doc, field):
    value = doc.get(field)
    if value is None:
        return (0, 0, "")
    if isinstance(value, datetime):
        dt = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
        return (1, dt.timestamp(), "")
    if isinstance(value, int | float):
        return (2, value, "")
    return (3, 0, str(value))


class _Cursor:
    def __init__(self, docs):
        self.docs = list(docs)

    def sort(self, keys):
        for field, direction in reversed(keys):
            self.docs.sort(key=lambda doc: _sort_value(doc, field), reverse=(direction < 0))
        return self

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


def _client_error(code: str, operation: str = "ListObjectVersions") -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": code}}, operation)


class FakeS3:
    def __init__(self, user_id):
        self.objects = {f"{user_id}/resume.pdf": b"pdf"}
        self.deleted: list[str] = []

    def list_object_versions(self, Bucket, Prefix, KeyMarker=None, VersionIdMarker=None):
        del Bucket, Prefix, KeyMarker, VersionIdMarker
        raise _client_error("NotImplemented")

    def list_objects_v2(self, Bucket, Prefix):
        del Bucket
        return {"Contents": [{"Key": key} for key in self.objects if key.startswith(Prefix)]}

    def delete_object(self, Bucket, Key, VersionId=None):
        del Bucket, VersionId
        self.deleted.append(Key)
        self.objects.pop(Key, None)

    def close(self):
        pass


class VersionedFakeS3:
    """In-memory versioned S3 supporting versions, delete markers, and pagination."""

    def __init__(self):
        self.versions: list[dict] = []
        self.delete_markers: list[dict] = []
        self.deleted: list[tuple[str, str | None]] = []

    def list_object_versions(self, Bucket, Prefix, KeyMarker=None, VersionIdMarker=None):
        del Bucket
        versions = [dict(row) for row in self.versions if row["Key"].startswith(Prefix)]
        markers = [dict(row) for row in self.delete_markers if row["Key"].startswith(Prefix)]
        if KeyMarker or VersionIdMarker:
            start = (KeyMarker or "", VersionIdMarker or "")
            versions = [r for r in versions if (r["Key"], r["VersionId"]) > start]
            markers = [r for r in markers if (r["Key"], r["VersionId"]) > start]
        return {"Versions": versions, "DeleteMarkers": markers, "IsTruncated": False}

    def delete_object(self, Bucket, Key, VersionId=None):
        del Bucket
        self.deleted.append((Key, VersionId))
        if VersionId is None:
            return
        self.versions = [
            r for r in self.versions if not (r["Key"] == Key and r["VersionId"] == VersionId)
        ]
        self.delete_markers = [
            r for r in self.delete_markers if not (r["Key"] == Key and r["VersionId"] == VersionId)
        ]

    def close(self):
        pass


def _as_cmp(value):
    if isinstance(value, datetime):
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    return value


def _match(doc, filt) -> bool:
    for key, value in filt.items():
        if key == "$and":
            if not all(_match(doc, clause) for clause in value):
                return False
        elif key == "$or":
            if not any(_match(doc, clause) for clause in value):
                return False
        elif isinstance(value, dict):
            actual = doc.get(key)
            for op, target in value.items():
                if op == "$in":
                    if actual not in target:
                        return False
                elif op == "$exists":
                    if (key in doc) != bool(target):
                        return False
                elif op == "$lte":
                    if actual is None or _as_cmp(actual) > _as_cmp(target):
                        return False
                elif op == "$lt":
                    if actual is None or _as_cmp(actual) >= _as_cmp(target):
                        return False
                else:
                    raise AssertionError(f"Unsupported fake mongo operator: {op}")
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
    t0 = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
    async with SessionFactory() as db:
        report = await delete_user_everywhere(db, mongo, user_id)
        assert report.queued and not report.s3 and not report.postgres
        assert "sensitive-name" not in str(report.errors)
        assert await heal_pending_deletions(db, mongo, now=t0) == 0
        assert len(mongo.deletion_requests.docs) == 1
        assert mongo.deletion_requests.docs[0]["status"] == "pending"
        assert mongo.deletion_requests.docs[0]["attempts"] == 1
        assert mongo.deletion_requests.docs[0]["next_attempt_at"] == t0 + timedelta(seconds=30)
        assert await db.get(User, user_id) is not None
        monkeypatch.setattr("app.privacy._cascade.get_s3_client", lambda: s3)
        monkeypatch.setattr(s3, "delete_object", lambda **kwargs: None)
        # Before backoff expires, the job is skipped without incrementing attempts.
        assert await heal_pending_deletions(db, mongo, now=t0 + timedelta(seconds=10)) == 0
        assert mongo.deletion_requests.docs[0]["attempts"] == 1
        # After backoff expires, the job runs again and stays pending if verification fails.
        assert await heal_pending_deletions(db, mongo, now=t0 + timedelta(seconds=31)) == 0
        assert mongo.deletion_requests.docs[0]["status"] == "pending"
        assert mongo.deletion_requests.docs[0]["attempts"] == 2
        assert mongo.deletion_requests.docs[0]["next_attempt_at"] == t0 + timedelta(seconds=91)
        monkeypatch.setattr(s3, "delete_object", real_delete)
        assert await heal_pending_deletions(db, mongo, now=t0 + timedelta(seconds=92)) == 1
        assert await heal_pending_deletions(db, mongo, now=t0 + timedelta(minutes=10)) == 0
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

    versioned = VersionedFakeS3()
    for page in (
        {"IsTruncated": True, "Versions": []},
        {"Versions": [{"Key": f"{uuid.uuid4()}/resume.pdf", "VersionId": "v1"}]},
        {"DeleteMarkers": [{"Key": f"{uuid.uuid4()}/resume.pdf", "VersionId": "dm1"}]},
        {"Versions": [{"Key": f"{uid}/resume.pdf", "VersionId": 123}]},
        {},
    ):
        versioned.list_object_versions = lambda page=page, **kwargs: page
        with pytest.raises(ValueError):
            erase_resume_objects(versioned, uid)
    assert not versioned.deleted


@pytest.mark.pure
def test_s3_deletes_all_versions_and_delete_markers_with_pagination():
    from app.privacy import erase_resume_objects

    uid = str(uuid.uuid4())
    other = f"{uuid.uuid4()}/resume.pdf"

    class PaginatedVersionedS3(VersionedFakeS3):
        def list_object_versions(self, Bucket, Prefix, KeyMarker=None, VersionIdMarker=None):
            del Bucket
            items = [("version", r) for r in self.versions if r["Key"].startswith(Prefix)] + [
                ("marker", r) for r in self.delete_markers if r["Key"].startswith(Prefix)
            ]
            items.sort(key=lambda pair: (pair[1]["Key"], pair[1]["VersionId"]))
            if KeyMarker or VersionIdMarker:
                start = (KeyMarker or "", VersionIdMarker or "")
                items = [pair for pair in items if (pair[1]["Key"], pair[1]["VersionId"]) > start]
            page_items = items[:1]
            truncated = len(items) > 1
            page: dict = {
                "Versions": [dict(r) for kind, r in page_items if kind == "version"],
                "DeleteMarkers": [dict(r) for kind, r in page_items if kind == "marker"],
                "IsTruncated": truncated,
            }
            if truncated:
                last = page_items[-1][1]
                page["NextKeyMarker"] = last["Key"]
                page["NextVersionIdMarker"] = last["VersionId"]
            return page

    s3 = PaginatedVersionedS3()
    s3.versions = [
        {"Key": f"{uid}/resume.pdf", "VersionId": "v1"},
        {"Key": f"{uid}/resume.pdf", "VersionId": "v2"},
        {"Key": other, "VersionId": "other-v1"},
    ]
    s3.delete_markers = [
        {"Key": f"{uid}/resume.pdf", "VersionId": "dm1"},
        {"Key": other, "VersionId": "other-dm1"},
    ]
    erase_resume_objects(s3, uid)
    assert s3.deleted == [
        (f"{uid}/resume.pdf", "dm1"),
        (f"{uid}/resume.pdf", "v1"),
        (f"{uid}/resume.pdf", "v2"),
    ]
    assert s3.versions == [{"Key": other, "VersionId": "other-v1"}]
    assert s3.delete_markers == [{"Key": other, "VersionId": "other-dm1"}]


@pytest.mark.pure
def test_s3_falls_back_only_for_unsupported_versioning_codes():
    from app.privacy import erase_resume_objects

    uid = str(uuid.uuid4())
    for code in ("NotImplemented", "MethodNotAllowed"):
        s3 = FakeS3(uid)
        s3.list_object_versions = lambda code=code, **kwargs: (_ for _ in ()).throw(
            _client_error(code)
        )
        erase_resume_objects(s3, uid)
        assert s3.objects == {}
        assert s3.deleted == [f"{uid}/resume.pdf"]

    for code in ("AccessDenied", "InternalError"):
        s3 = FakeS3(uid)
        s3.list_object_versions = lambda code=code, **kwargs: (_ for _ in ()).throw(
            _client_error(code)
        )
        with pytest.raises(ClientError) as exc_info:
            erase_resume_objects(s3, uid)
        assert exc_info.value.response["Error"]["Code"] == code
        assert s3.deleted == []

    conn_s3 = FakeS3(uid)
    conn_s3.list_object_versions = lambda **kwargs: (_ for _ in ()).throw(
        ConnectionError("network down")
    )
    with pytest.raises(ConnectionError):
        erase_resume_objects(conn_s3, uid)
    assert conn_s3.deleted == []


@pytest.mark.pure
def test_s3_versioned_incomplete_delete_raises():
    from app.privacy import erase_resume_objects

    uid = str(uuid.uuid4())
    s3 = VersionedFakeS3()
    s3.delete_markers = [{"Key": f"{uid}/resume.pdf", "VersionId": "dm1"}]
    s3.delete_object = lambda **kwargs: None
    with pytest.raises(RuntimeError, match="incomplete"):
        erase_resume_objects(s3, uid)


@pytest.mark.pure
@pytest.mark.asyncio
async def test_healer_order_backoff_dedup_track_ids_and_retry_queued(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("RESILIENCE_DB_WRITE_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_DB_WRITE_BASE_DELAY_S", "0")

    async def _quiet(*_args, **_kwargs):
        return None

    monkeypatch.setattr("app.resilience._runner.record_incident", _quiet)
    monkeypatch.setattr("app.privacy._cascade.record_incident", _quiet)

    now = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
    uid_old = str(uuid.uuid4())
    uid_new = str(uuid.uuid4())
    uid_future = str(uuid.uuid4())
    uid_exhausted = str(uuid.uuid4())
    track_a = str(uuid.uuid4())
    track_b = str(uuid.uuid4())

    mongo = FakeMongo()
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_exhausted,
            "step": "s3",
            "track_ids": [],
            "status": "pending",
            "attempts": 8,
            "updated_at": now - timedelta(hours=5),
            "next_attempt_at": now - timedelta(hours=5),
        }
    )
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_future,
            "step": "s3",
            "track_ids": [],
            "status": "pending",
            "attempts": 1,
            "updated_at": now - timedelta(hours=4),
            "next_attempt_at": now + timedelta(minutes=10),
        }
    )
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_new,
            "step": "s3",
            "track_ids": [],
            "status": "pending",
            "attempts": 0,
            "updated_at": now - timedelta(minutes=1),
            "next_attempt_at": now - timedelta(minutes=1),
        }
    )
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_old,
            "step": "qdrant",
            "track_ids": [track_a],
            "status": "pending",
            "attempts": 0,
            "updated_at": now - timedelta(minutes=10),
            "next_attempt_at": now - timedelta(minutes=10),
        }
    )
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_old,
            "step": "s3",
            "track_ids": [track_b],
            "status": "pending",
            "attempts": 0,
            "updated_at": now - timedelta(minutes=5),
            "next_attempt_at": now - timedelta(minutes=5),
        }
    )

    seen_calls: list[tuple[str, list[str]]] = []

    async def fake_delete(db, mongo_db, user_id, *, s3=None, _retry=False, _track_ids=None):
        del db, mongo_db, s3
        assert _retry is True
        seen_calls.append((str(user_id), list(_track_ids or [])))
        return DeletionReport(user_id=str(user_id), postgres=True, mongo=True, qdrant=True, s3=True)

    monkeypatch.setattr("app.privacy._cascade.delete_user_everywhere", fake_delete)
    healed = await heal_pending_deletions(object(), mongo, now=now)
    assert healed == 2
    assert seen_calls == [
        (uid_old, sorted([track_a, track_b])),
        (uid_new, []),
    ]
    statuses = {doc["user_id"]: doc["status"] for doc in mongo.deletion_requests.docs}
    assert statuses[uid_old] == "healed"
    assert statuses[uid_new] == "healed"
    assert statuses[uid_future] == "pending"
    assert statuses[uid_exhausted] == "pending"

    concept_calls: list[tuple[str, dict]] = []

    async def record_vec(collection, filters):
        concept_calls.append((collection, filters))

    async def fake_store():
        return SimpleNamespace(delete_where=record_vec)

    class _EmptyResult:
        def scalars(self):
            return self

        def all(self):
            return []

    class _EmptyDb:
        async def execute(self, _stmt):
            return _EmptyResult()

        async def commit(self):
            return None

        async def rollback(self):
            return None

    monkeypatch.setattr("app.privacy._cascade.delete_user_everywhere", delete_user_everywhere)
    monkeypatch.setattr("app.privacy._cascade.get_store", fake_store)
    with override_for_tests(qdrant_retrieval=True):
        await delete_user_everywhere(
            _EmptyDb(),
            mongo,
            uid_old,
            s3=FakeS3(uid_old),
            _retry=True,
            _track_ids=[track_a, track_b],
        )
    assert ("vault_items", {"user_id": uid_old}) in concept_calls
    assert ("concepts", {"track_id": track_a}) in concept_calls
    assert ("concepts", {"track_id": track_b}) in concept_calls


@pytest.mark.pure
@pytest.mark.asyncio
async def test_healer_backoff_and_exhaustion_error_logging(monkeypatch):
    errors_logged: list[tuple[str, dict]] = []
    warnings_logged: list[tuple[str, dict]] = []

    monkeypatch.setattr(
        "app.privacy._cascade.log.error",
        lambda event, **kw: errors_logged.append((event, kw)),
    )
    monkeypatch.setattr(
        "app.privacy._cascade.log.warning",
        lambda event, **kw: warnings_logged.append((event, kw)),
    )

    now = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
    uid_fail = str(uuid.uuid4())
    uid_ready = str(uuid.uuid4())
    mongo = FakeMongo()
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_fail,
            "step": "s3",
            "track_ids": [],
            "status": "pending",
            "attempts": 0,
            "updated_at": now - timedelta(minutes=5),
            "next_attempt_at": now - timedelta(minutes=5),
        }
    )

    async def always_fail(db, mongo_db, user_id, *, s3=None, _retry=False, _track_ids=None):
        del db, mongo_db, s3, _retry, _track_ids
        return DeletionReport(user_id=str(user_id), errors=["s3: ClientError"])

    monkeypatch.setattr("app.privacy._cascade.delete_user_everywhere", always_fail)
    assert await heal_pending_deletions(object(), mongo, now=now, max_attempts=2) == 0
    doc = mongo.deletion_requests.docs[0]
    assert doc["attempts"] == 1
    assert doc["next_attempt_at"] == now + timedelta(seconds=30)
    assert doc["last_error"] == "s3: ClientError"
    assert warnings_logged[0][0] == "deletion_heal_retry_scheduled"
    assert errors_logged == []

    # Second failure reaches max_attempts=2 and logs an error; job is skipped thereafter.
    later = now + timedelta(seconds=31)
    assert await heal_pending_deletions(object(), mongo, now=later, max_attempts=2) == 0
    assert doc["attempts"] == 2
    assert doc["next_attempt_at"] == later + timedelta(seconds=60)
    assert errors_logged[0][0] == "deletion_heal_exhausted"

    # A healthy newer job is NOT blocked by the exhausted older job.
    await mongo.deletion_requests.insert_one(
        {
            "user_id": uid_ready,
            "step": "s3",
            "track_ids": [],
            "status": "pending",
            "attempts": 0,
            "updated_at": later,
            "next_attempt_at": later,
        }
    )

    async def heal_only_ready(db, mongo_db, user_id, *, s3=None, _retry=False, _track_ids=None):
        del db, mongo_db, s3, _retry, _track_ids
        assert str(user_id) == uid_ready
        return DeletionReport(user_id=str(user_id), postgres=True, mongo=True, qdrant=True, s3=True)

    monkeypatch.setattr("app.privacy._cascade.delete_user_everywhere", heal_only_ready)
    assert (
        await heal_pending_deletions(
            object(), mongo, now=later + timedelta(minutes=5), max_attempts=2
        )
        == 1
    )
    statuses = {d["user_id"]: d["status"] for d in mongo.deletion_requests.docs}
    assert statuses == {uid_fail: "pending", uid_ready: "healed"}


@pytest.mark.pure
@pytest.mark.asyncio
async def test_retry_failure_does_not_set_queued_and_preserves_saved_track_ids(monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setenv("RESILIENCE_DB_WRITE_MAX_ATTEMPTS", "1")
    monkeypatch.setenv("RESILIENCE_DB_WRITE_BASE_DELAY_S", "0")

    async def _quiet(*_args, **_kwargs):
        return None

    monkeypatch.setattr("app.resilience._runner.record_incident", _quiet)
    monkeypatch.setattr("app.privacy._cascade.record_incident", _quiet)

    class _EmptyResult:
        def scalars(self):
            return self

        def all(self):
            return []

    class _FakeDb:
        async def execute(self, _stmt):
            return _EmptyResult()

        async def commit(self):
            return None

        async def rollback(self):
            return None

    uid = str(uuid.uuid4())
    saved_track = str(uuid.uuid4())
    mongo = FakeMongo()
    vec_calls: list[tuple[str, dict]] = []

    async def record_vec(collection, filters):
        vec_calls.append((collection, filters))

    async def fake_store():
        return SimpleNamespace(delete_where=record_vec)

    monkeypatch.setattr("app.privacy._cascade.get_store", fake_store)
    failing_s3 = FakeS3(uid)
    failing_s3.list_object_versions = lambda **kwargs: (_ for _ in ()).throw(
        _client_error("AccessDenied")
    )

    with override_for_tests(qdrant_retrieval=True):
        report = await delete_user_everywhere(
            _FakeDb(),
            mongo,
            uid,
            s3=failing_s3,
            _retry=True,
            _track_ids=[saved_track],
        )

    assert report.errors == ["s3: ClientError"]
    assert report.queued is False
    assert mongo.deletion_requests.docs == []
    assert ("concepts", {"track_id": saved_track}) in vec_calls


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
