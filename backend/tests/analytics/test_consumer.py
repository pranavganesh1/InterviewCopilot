"""The consumer stores a batch and creates the events collection."""

import json
from datetime import UTC, datetime

from mongomock_motor import AsyncMongoMockClient

from app.analytics import consume_batch


async def test_consume_batch_inserts():
    db = AsyncMongoMockClient()["analytics_consume"]
    ts = datetime(2026, 11, 30, 12, 0, tzinfo=UTC).isoformat()
    raw = json.dumps(
        {"v": 1, "name": "session_started", "ts": ts, "user_id": "u", "props": {}}
    ).encode()
    stored = await consume_batch([raw, raw], db)
    assert stored == 2
    docs = await db.analytics_events.find({}).to_list(length=10)
    assert len(docs) == 2
    assert docs[0]["name"] == "session_started"
    assert isinstance(docs[0]["ts"], datetime)
