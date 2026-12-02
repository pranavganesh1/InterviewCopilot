"""Remove a user or a vault item from Postgres, Mongo, Qdrant, and S3."""

import contextlib
from datetime import UTC, datetime

from sqlalchemy import delete, select

from app.models.auth_token import RefreshToken
from app.models.interview import InterviewSession
from app.models.metrics import SessionMetrics, UserAnswerPattern, UserConceptMastery
from app.models.track import Track
from app.models.user import User
from app.models.vault import VaultItem
from app.privacy.contracts import DeletionReport
from app.resilience import Phase, run_phase
from app.resilience.incidents import record as record_incident
from app.retrieval import delete_where

_MONGO_DELETE = (
    "conversations",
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
        return f"{step}: {exc}"
    return None


async def _queue(mongo_db, user_id: str, step: str, *, track_ids: list[str]) -> None:
    if mongo_db is None:
        return
    await mongo_db.deletion_requests.insert_one(
        {
            "user_id": str(user_id),
            "step": step,
            "track_ids": track_ids,
            "status": "pending",
            "created_at": datetime.now(UTC),
        }
    )


async def _mongo_user(mongo_db, user_id: str, session_ids: list[str]) -> None:
    uid = str(user_id)
    for name in _MONGO_DELETE:
        await getattr(mongo_db, name).delete_many({"user_id": uid})
    if session_ids:
        await mongo_db.interview_traces.delete_many({"session_id": {"$in": session_ids}})
    await mongo_db.llm_call_logs.update_many({"user_id": uid}, {"$unset": {"user_id": ""}})
    await mongo_db.analytics_events.update_many({"user_id": uid}, {"$set": {"user_id": None}})


async def _qdrant_user(user_id: str, track_ids: list[str]) -> None:
    await delete_where("vault_items", {"user_id": str(user_id)})
    for track_id in track_ids:
        await delete_where("concepts", {"track_id": str(track_id)})


def _s3_resumes(s3, user_id: str) -> None:
    if s3 is None:
        return
    from app.db.s3 import RESUME_BUCKET

    listed = s3.list_objects_v2(Bucket=RESUME_BUCKET, Prefix=f"{user_id}/")
    for row in listed.get("Contents") or []:
        s3.delete_object(Bucket=RESUME_BUCKET, Key=row["Key"])


async def delete_user_everywhere(db, mongo_db, user_id, *, s3=None) -> DeletionReport:
    uid = str(user_id)
    report = DeletionReport(user_id=uid)
    sessions = (
        (await db.execute(select(InterviewSession).where(InterviewSession.user_id == user_id)))
        .scalars()
        .all()
    )
    tracks = (await db.execute(select(Track.id).where(Track.user_id == user_id))).scalars().all()
    track_ids = [str(track_id) for track_id in tracks]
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
        _s3_resumes(s3, uid)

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


async def heal_pending_deletions(db, mongo_db) -> int:
    """Retry queued deletions. A store that still fails stays pending."""
    if mongo_db is None:
        return 0
    cursor = mongo_db.deletion_requests.find({"status": "pending"})
    docs = await cursor.to_list(length=20)
    healed = 0
    for doc in docs:
        report = await delete_user_everywhere(db, mongo_db, doc["user_id"])
        if report.errors:
            continue
        await mongo_db.deletion_requests.update_many(
            {"user_id": doc["user_id"], "status": "pending"},
            {"$set": {"status": "healed"}},
        )
        healed += 1
    return healed
