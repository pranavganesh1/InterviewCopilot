"""Remove a user or a vault item from Postgres, Mongo, Qdrant, and S3."""

import asyncio
import contextlib
from datetime import UTC, datetime, timedelta

from botocore.exceptions import ClientError
from sqlalchemy import delete, select

from app.core.logging import get_logger
from app.db.s3 import get_s3_client
from app.flags import Flag, is_enabled
from app.models.auth_token import RefreshToken
from app.models.interview import InterviewSession
from app.models.metrics import SessionMetrics, UserAnswerPattern, UserConceptMastery
from app.models.track import Track
from app.models.user import User
from app.models.vault import VaultItem
from app.privacy.contracts import DeletionReport
from app.resilience import Phase, run_phase
from app.resilience.incidents import record as record_incident
from app.retrieval import NullStore, delete_where, get_store

log = get_logger(__name__)

_UNSUPPORTED_VERSIONING_CODES = frozenset({"NotImplemented", "MethodNotAllowed"})
_DEFAULT_MAX_ATTEMPTS = 8
_BACKOFF_BASE_SECONDS = 30.0
_BACKOFF_MAX_SECONDS = 3600.0

_MONGO_DELETE = (
    "conversations",
    "onboarding_conversations",
    "deep_dive_prompts",
    "readiness_cache",
    "coach_contexts",
    "deep_dive_runs",
    "idempotency_keys",
    "usage_daily",
)


async def _phase(step: str, work, entity: dict) -> str | None:
    async def attempt(_ctx):
        await work()
        return True

    try:
        await run_phase(
            Phase.DB_WRITE, attempt, entity={"module": "privacy", "step": step, **entity}
        )
    except Exception as exc:  # noqa: BLE001 — the healer retries a failed store
        with contextlib.suppress(Exception):
            await record_incident(
                Phase.DB_WRITE.value,
                "privacy",
                step,
                entity=entity,
                error=exc,
                exhausted=True,
            )
        return f"{step}: {type(exc).__name__}"
    return None


def _as_utc(value) -> datetime | None:
    if not isinstance(value, datetime):
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


async def _queue(mongo_db, user_id: str, step: str, *, track_ids: list[str]) -> None:
    if mongo_db is None:
        return
    now = datetime.now(UTC)
    await mongo_db.deletion_requests.insert_one(
        {
            "user_id": str(user_id),
            "step": step,
            "track_ids": sorted({str(track_id) for track_id in track_ids if track_id}),
            "status": "pending",
            "attempts": 0,
            "created_at": now,
            "updated_at": now,
            "next_attempt_at": now,
        }
    )


async def _mongo_user(mongo_db, user_id: str, session_ids: list[str]) -> None:
    from app.services.readiness import evict_user_cache

    uid = str(user_id)
    evict_user_cache(uid)
    for name in _MONGO_DELETE:
        await getattr(mongo_db, name).delete_many({"user_id": uid})
    if session_ids:
        await mongo_db.interview_traces.delete_many({"session_id": {"$in": session_ids}})
    await mongo_db.llm_call_logs.update_many({"user_id": uid}, {"$unset": {"user_id": ""}})
    await mongo_db.analytics_events.update_many({"user_id": uid}, {"$set": {"user_id": None}})


async def _qdrant_user(user_id: str, track_ids: list[str]) -> None:
    if not is_enabled(Flag.QDRANT_RETRIEVAL):
        return
    store = await get_store()
    if isinstance(store, NullStore):
        raise RuntimeError("Vector deletion unavailable")
    await store.delete_where("vault_items", {"user_id": str(user_id)})
    for track_id in track_ids:
        await store.delete_where("concepts", {"track_id": str(track_id)})


def _erase_objects_v2(s3, bucket: str, prefix: str) -> None:
    seen: set[str] = set()
    token: str | None = None

    def page(token: str | None):
        options = {"ContinuationToken": token} if token else {}
        data = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, **options)
        if "Contents" not in data and data.get("KeyCount") != 0:
            raise ValueError("Invalid storage response")
        return data

    while True:
        data = page(token)
        for row in data.get("Contents") or ():
            key = row.get("Key")
            if not isinstance(key, str) or not key.startswith(prefix):
                raise ValueError("Unexpected object prefix")
            s3.delete_object(Bucket=bucket, Key=key)
        if not data.get("IsTruncated"):
            break
        token = data.get("NextContinuationToken")
        if not token or token in seen:
            raise ValueError("Invalid storage pagination")
        seen.add(token)
    remaining = page(None)
    if remaining.get("Contents") or remaining.get("IsTruncated"):
        raise RuntimeError("Storage deletion incomplete")


def _erase_object_versions(s3, bucket: str, prefix: str) -> None:
    seen: set[tuple[str, str | None]] = set()
    key_marker: str | None = None
    version_id_marker: str | None = None

    def page(k_marker: str | None, v_marker: str | None):
        options: dict[str, str] = {}
        if k_marker:
            options["KeyMarker"] = k_marker
        if v_marker:
            options["VersionIdMarker"] = v_marker
        data = s3.list_object_versions(Bucket=bucket, Prefix=prefix, **options)
        if (
            "Versions" not in data
            and "DeleteMarkers" not in data
            and data.get("IsTruncated") is not False
        ):
            raise ValueError("Invalid storage response")
        return data

    while True:
        if key_marker is None and version_id_marker is None and not seen:
            try:
                data = page(None, None)
            except ClientError as exc:
                code = str(exc.response.get("Error", {}).get("Code", "") or "")
                if code in _UNSUPPORTED_VERSIONING_CODES:
                    log.warning(
                        "s3_list_object_versions_unsupported",
                        module="privacy",
                        error_code=code,
                    )
                    _erase_objects_v2(s3, bucket, prefix)
                    return
                raise
        else:
            data = page(key_marker, version_id_marker)

        for row in (*(data.get("Versions") or ()), *(data.get("DeleteMarkers") or ())):
            key = row.get("Key")
            if not isinstance(key, str) or not key.startswith(prefix):
                raise ValueError("Unexpected object prefix")
            version_id = row.get("VersionId")
            if version_id is not None and not isinstance(version_id, str):
                raise ValueError("Invalid object version")
            delete_kwargs = {"Bucket": bucket, "Key": key}
            if version_id:
                delete_kwargs["VersionId"] = version_id
            s3.delete_object(**delete_kwargs)

        if not data.get("IsTruncated"):
            break
        next_key = data.get("NextKeyMarker")
        next_version = data.get("NextVersionIdMarker")
        if next_version is not None and not isinstance(next_version, str):
            raise ValueError("Invalid storage pagination")
        marker = (next_key, next_version)
        if not isinstance(next_key, str) or not next_key or marker in seen:
            raise ValueError("Invalid storage pagination")
        seen.add(marker)
        key_marker, version_id_marker = next_key, next_version

    remaining = page(None, None)
    if remaining.get("Versions") or remaining.get("DeleteMarkers") or remaining.get("IsTruncated"):
        raise RuntimeError("Storage deletion incomplete")


def erase_resume_objects(s3, user_id: str) -> None:
    """Delete one candidate's objects (all versions and delete markers) and verify emptiness."""
    from uuid import UUID

    from app.db.s3 import RESUME_BUCKET

    user_id = str(UUID(str(user_id)))

    if s3 is None:
        client = get_s3_client()
        try:
            erase_resume_objects(client, user_id)
        finally:
            if hasattr(client, "close"):
                client.close()
        return
    _erase_object_versions(s3, RESUME_BUCKET, f"{user_id}/")


async def delete_user_everywhere(
    db,
    mongo_db,
    user_id,
    *,
    s3=None,
    _retry=False,
    _track_ids: list[str] | None = None,
) -> DeletionReport:
    uid = str(user_id)
    report = DeletionReport(user_id=uid)
    if mongo_db is None:
        report.errors.append("Deletion queue unavailable")
        return report
    sessions = (
        (await db.execute(select(InterviewSession).where(InterviewSession.user_id == user_id)))
        .scalars()
        .all()
    )
    tracks = (await db.execute(select(Track.id).where(Track.user_id == user_id))).scalars().all()
    known_tracks = {str(track_id) for track_id in tracks}
    if _track_ids:
        known_tracks.update(str(track_id) for track_id in _track_ids if track_id)
    track_ids = sorted(known_tracks)
    session_ids = [str(row.id) for row in sessions]
    now = datetime.now(UTC)
    for row in sessions:
        if row.status == "in_progress":
            row.status = "aborted"
            row.completed_at = now
            report.aborted_sessions += 1
    await db.commit()

    async def mongo():
        await _mongo_user(mongo_db, uid, session_ids)

    async def vectors():
        await _qdrant_user(uid, track_ids)

    async def files():
        await asyncio.to_thread(erase_resume_objects, s3, uid)

    async def postgres():
        await db.execute(delete(SessionMetrics).where(SessionMetrics.user_id == user_id))
        await db.execute(delete(UserConceptMastery).where(UserConceptMastery.user_id == user_id))
        await db.execute(delete(UserAnswerPattern).where(UserAnswerPattern.user_id == user_id))
        await db.execute(delete(RefreshToken).where(RefreshToken.user_id == user_id))
        await db.execute(delete(User).where(User.id == user_id))
        await db.commit()

    for name, work, flag in (
        ("mongo", mongo, "mongo"),
        ("qdrant", vectors, "qdrant"),
        ("s3", files, "s3"),
        ("postgres", postgres, "postgres"),
    ):
        error = await _phase(name, work, {"user_id": uid})
        if error:
            report.errors.append(error)
            await db.rollback()
            if not _retry:
                await _queue(mongo_db, uid, name, track_ids=track_ids)
                report.queued = True
            return report
        setattr(report, flag, True)
    return report


async def delete_vault_item_everywhere(db, user_id, item_id) -> bool:
    item = await db.get(VaultItem, item_id)
    if item is None or item.user_id != user_id:
        return False

    async def vectors():
        await delete_where("vault_items", {"user_id": str(user_id), "doc_id": str(item_id)})

    error = await _phase(
        "vault_vector", vectors, {"user_id": str(user_id), "item_id": str(item_id)}
    )
    if error:
        return False
    await db.delete(item)
    await db.commit()
    return True


async def heal_pending_deletions(
    db,
    mongo_db,
    *,
    now: datetime | None = None,
    max_attempts: int = _DEFAULT_MAX_ATTEMPTS,
    limit: int = 20,
) -> int:
    """Retry queued deletions with deterministic order, backoff, and per-user deduplication."""
    if mongo_db is None:
        return 0
    moment = _as_utc(now) or datetime.now(UTC)
    query = {
        "status": "pending",
        "$and": [
            {
                "$or": [
                    {"next_attempt_at": {"$exists": False}},
                    {"next_attempt_at": None},
                    {"next_attempt_at": {"$lte": moment}},
                ]
            },
            {
                "$or": [
                    {"attempts": {"$exists": False}},
                    {"attempts": {"$lt": max_attempts}},
                ]
            },
        ],
    }
    cursor = mongo_db.deletion_requests.find(query).sort(
        [("updated_at", 1), ("next_attempt_at", 1), ("created_at", 1), ("_id", 1)]
    )
    docs = await cursor.to_list(length=limit)
    batches: dict[str, dict] = {}
    for doc in docs:
        next_attempt = _as_utc(doc.get("next_attempt_at"))
        if next_attempt is not None and next_attempt > moment:
            continue
        attempts = int(doc.get("attempts") or 0)
        if attempts >= max_attempts:
            log.error(
                "deletion_heal_exhausted",
                module="privacy",
                user_id=str(doc["user_id"]),
                attempts=attempts,
            )
            continue
        uid = str(doc["user_id"])
        entry = batches.get(uid)
        if entry is None:
            entry = {
                "user_id": doc["user_id"],
                "ids": [],
                "track_ids": set(),
                "attempts": 0,
            }
            batches[uid] = entry
        if "_id" in doc:
            entry["ids"].append(doc["_id"])
        entry["attempts"] = max(entry["attempts"], attempts)
        for tid in doc.get("track_ids") or ():
            if tid:
                entry["track_ids"].add(str(tid))

    healed = 0
    for uid, entry in batches.items():
        all_pending = await mongo_db.deletion_requests.find(
            {"user_id": uid, "status": "pending"}
        ).to_list(length=100)
        track_ids = set(entry["track_ids"])
        for pending in all_pending:
            for tid in pending.get("track_ids") or ():
                if tid:
                    track_ids.add(str(tid))
        report = await delete_user_everywhere(
            db,
            mongo_db,
            entry["user_id"],
            _retry=True,
            _track_ids=sorted(track_ids),
        )
        if report.errors:
            next_attempts = entry["attempts"] + 1
            delay = min(_BACKOFF_MAX_SECONDS, _BACKOFF_BASE_SECONDS * (2 ** (next_attempts - 1)))
            filt = (
                {"_id": {"$in": entry["ids"]}, "status": "pending"}
                if entry["ids"]
                else {"user_id": uid, "status": "pending"}
            )
            await mongo_db.deletion_requests.update_many(
                filt,
                {
                    "$set": {
                        "attempts": next_attempts,
                        "updated_at": moment,
                        "next_attempt_at": moment + timedelta(seconds=delay),
                        "last_error": "; ".join(report.errors),
                    }
                },
            )
            if next_attempts >= max_attempts:
                log.error(
                    "deletion_heal_exhausted",
                    module="privacy",
                    user_id=uid,
                    attempts=next_attempts,
                    errors=report.errors,
                )
            else:
                log.warning(
                    "deletion_heal_retry_scheduled",
                    module="privacy",
                    user_id=uid,
                    attempts=next_attempts,
                    retry_in_seconds=delay,
                    errors=report.errors,
                )
            continue
        await mongo_db.deletion_requests.update_many(
            {"user_id": uid, "status": "pending"},
            {"$set": {"status": "healed", "updated_at": moment}},
        )
        healed += 1
    return healed
