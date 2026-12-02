"""Batch analytics events into Mongo. The time-series collection expires after a year."""

import json
from datetime import datetime

_EXPIRE_SECONDS = 365 * 24 * 60 * 60


async def ensure_analytics_collection(mongo_db) -> None:
    names = await mongo_db.list_collection_names()
    if "analytics_events" in names:
        return
    try:
        await mongo_db.create_collection(
            "analytics_events",
            timeseries={"timeField": "ts", "metaField": "name"},
            expireAfterSeconds=_EXPIRE_SECONDS,
        )
    except Exception:
        # mongomock has no time-series collections; a normal collection still stores events.
        await mongo_db.create_collection("analytics_events")


def _load(raw: bytes) -> dict:
    data = json.loads(raw)
    ts = data.get("ts")
    if isinstance(ts, str):
        data["ts"] = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return data


async def consume_batch(msgs: list[bytes], mongo_db) -> int:
    if not msgs:
        return 0
    from app.core.tracing import span

    with span("nats", subject="analytics.events", operation="consume"):
        await ensure_analytics_collection(mongo_db)
        docs = [_load(raw) for raw in msgs]
        await mongo_db.analytics_events.insert_many(docs)
    return len(docs)
