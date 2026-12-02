"""Mongo trace documents for explorative turns. Writes never raise."""

from datetime import UTC, datetime

TRACE_TTL_DAYS = 180
COLLECTION = "interview_traces"


async def ensure_trace_indexes(mongo_db) -> None:
    coll = mongo_db[COLLECTION]
    await coll.create_index([("session_id", 1), ("turn_index", 1)], unique=True)
    await coll.create_index("created_at", expireAfterSeconds=TRACE_TTL_DAYS * 24 * 60 * 60)


async def write_trace(mongo_db, doc: dict) -> None:
    if mongo_db is None:
        return
    payload = {"created_at": datetime.now(UTC), **doc}
    try:
        await mongo_db[COLLECTION].insert_one(payload)
    except Exception:  # noqa: BLE001 — a trace miss must not fail the turn
        return
