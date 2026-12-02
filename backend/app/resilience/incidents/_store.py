"""Mongo incident store. Open rows collapse by fingerprint."""

import asyncio
import uuid
from datetime import UTC, datetime

from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo.errors import DuplicateKeyError

from app.analytics import emit
from app.core.logging import get_logger
from app.resilience.incidents.contracts import (
    COLLECTION,
    Incident,
    entity_ids,
    fingerprint,
    sample_error,
)

log = get_logger(__name__)

_indexes_ready: set[int] = set()
_loop_dbs: dict[int, AsyncIOMotorDatabase] = {}


def _db() -> AsyncIOMotorDatabase:
    from app.db.mongo import get_mongo_db

    loop_id = id(asyncio.get_running_loop())
    db = _loop_dbs.get(loop_id)
    if db is None:
        db = get_mongo_db()
        _loop_dbs[loop_id] = db
    return db


async def ensure_indexes(mongo_db: AsyncIOMotorDatabase) -> None:
    key = id(mongo_db)
    if key in _indexes_ready:
        return
    coll = mongo_db[COLLECTION]
    await coll.create_index(
        "fingerprint",
        unique=True,
        name="uq_open_incident_fingerprint",
        partialFilterExpression={"status": {"$in": ["open", "exhausted"]}},
    )
    await coll.create_index(
        "resolved_at",
        name="ttl_resolved_incidents",
        expireAfterSeconds=90 * 24 * 3600,
    )
    _indexes_ready.add(key)


def _status(exhausted: bool) -> str:
    return "exhausted" if exhausted else "open"


def _is_user_key_rejection(error: BaseException) -> bool:
    cause = getattr(getattr(error, "cause", None), "value", None)
    return cause == "auth_failed" and getattr(error, "key_source", None) == "user"


async def record(
    phase: str,
    module: str,
    cause: str,
    *,
    entity: dict | None,
    error: BaseException,
    exhausted: bool,
) -> None:
    if _is_user_key_rejection(error):
        # The user's own key was rejected: they fix it in Profile; it is not an
        # operations incident for the admin.
        return
    mongo_db = _db()
    await ensure_indexes(mongo_db)
    now = datetime.now(UTC)
    fp = fingerprint(phase, module, cause, entity)
    ids = entity_ids(entity)
    text = sample_error(error)
    coll = mongo_db[COLLECTION]
    query = {"fingerprint": fp, "status": {"$in": ["open", "exhausted"]}}
    update = {
        "$inc": {"count": 1},
        "$set": {
            "last_seen": now,
            "status": _status(exhausted),
            "sample_error": text,
            "entity_ids": ids,
            "attempts": 1,
        },
        "$push": {"recent_entities": {"$each": [ids], "$slice": -20}},
    }
    result = await coll.update_one(query, update)
    if result.matched_count:
        return
    doc = {
        "id": str(uuid.uuid4()),
        "fingerprint": fp,
        "phase": phase,
        "module": module,
        "cause": cause,
        "entity_ids": ids,
        "recent_entities": [ids] if ids else [],
        "sample_error": text,
        "count": 1,
        "attempts": 1,
        "first_seen": now,
        "last_seen": now,
        "status": _status(exhausted),
    }
    try:
        await coll.insert_one(doc)
    except DuplicateKeyError:
        await coll.update_one(query, update)
        return
    emit("incident_opened", phase=phase, module=module, cause=cause, fingerprint=fp)
    log.info(
        "incident_opened",
        module="resilience.incidents",
        phase=phase,
        cause=cause,
        exhausted=exhausted,
    )


async def resolve_matching(phase: str, module: str) -> int:
    mongo_db = _db()
    await ensure_indexes(mongo_db)
    now = datetime.now(UTC)
    result = await mongo_db[COLLECTION].update_many(
        {"phase": phase, "module": module, "status": {"$in": ["open", "exhausted"]}},
        {"$set": {"status": "auto_resolved", "resolved_at": now}},
    )
    changed = int(result.modified_count)
    if changed:
        emit("incident_resolved", phase=phase, module=module, count=changed)
        log.info(
            "incident_resolved",
            module="resilience.incidents",
            phase=phase,
            resolved=changed,
        )
    return changed


async def summary() -> dict:
    mongo_db = _db()
    await ensure_indexes(mongo_db)
    return await summary_in(mongo_db)


async def summary_in(mongo_db: AsyncIOMotorDatabase) -> dict:
    coll = mongo_db[COLLECTION]
    open_count = await coll.count_documents({"status": "open"})
    exhausted_count = await coll.count_documents({"status": "exhausted"})
    by_module: dict[str, int] = {}
    pipeline = [
        {"$match": {"status": {"$in": ["open", "exhausted"]}}},
        {"$group": {"_id": "$module", "n": {"$sum": 1}}},
    ]
    async for row in coll.aggregate(pipeline):
        by_module[str(row["_id"])] = int(row["n"])
    return {"open": open_count, "exhausted": exhausted_count, "by_module": by_module}


async def list_incidents(
    *,
    status: str | None = None,
    module: str | None = None,
    limit: int = 50,
    mongo_db: AsyncIOMotorDatabase | None = None,
) -> list[Incident]:
    mongo_db = mongo_db or _db()
    await ensure_indexes(mongo_db)
    query: dict = {}
    if status:
        query["status"] = status
    if module:
        query["module"] = module
    cursor = mongo_db[COLLECTION].find(query).sort("last_seen", -1).limit(max(1, min(limit, 200)))
    rows = await cursor.to_list(length=max(1, min(limit, 200)))
    return [Incident.model_validate(row) for row in rows]
