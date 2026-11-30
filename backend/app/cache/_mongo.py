"""Mongo cache. Values are JSON-safe documents; expiry is checked on read."""

import time
from typing import Any


class MongoCache:
    def __init__(self, db) -> None:
        self._values = db["cache_entries"]
        self._windows = db["cache_windows"]

    async def get(self, key: str) -> Any | None:
        doc = await self._values.find_one({"_id": key})
        if doc is None:
            return None
        if doc.get("expires_at", 0) <= time.time():
            await self._values.delete_one({"_id": key})
            return None
        return doc.get("value")

    async def set(self, key: str, value: Any, ttl_s: int) -> None:
        await self._values.update_one(
            {"_id": key},
            {"$set": {"value": value, "expires_at": time.time() + ttl_s}},
            upsert=True,
        )

    async def delete(self, key: str) -> None:
        await self._values.delete_one({"_id": key})

    async def incr_window(self, key: str, window_s: int) -> int:
        now = time.time()
        doc = await self._windows.find_one({"_id": key})
        hits = [stamp for stamp in (doc or {}).get("hits", []) if now - stamp < window_s]
        hits.append(now)
        await self._windows.update_one({"_id": key}, {"$set": {"hits": hits}}, upsert=True)
        return len(hits)
