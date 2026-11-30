"""Atomic fixed-window counters backed by MongoDB.

There is deliberately no process-local dictionary: every request mutates one
document with ``findOneAndUpdate`` + ``$inc`` + upsert, so all workers and all
concurrent requests share a single counter. A TTL index removes expired
buckets automatically. If an ``app.cache.incr_window`` helper is added later,
only this private module needs to change.
"""

from __future__ import annotations

import hashlib
import math
import re
from datetime import UTC, datetime

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase
from pymongo import ReturnDocument

from app.limits.contracts import LimitScope, PolicyName, RateLimitDecision

log = structlog.get_logger("limits")

RATE_LIMIT_COLLECTION = "rate_limit_windows"
_SAFE_IDENTITY = re.compile(r"[A-Za-z0-9_.:@-]{1,128}\Z")
_INDEX_READY: set[str] = set()


def window_key(policy: PolicyName | str, scope: LimitScope | str, identity: str) -> str:
    """Build a bounded, collision-safe counter key from an identity."""
    raw = str(identity).strip()
    if not _SAFE_IDENTITY.fullmatch(raw):
        raw = "sha256:" + hashlib.sha256(str(identity).encode("utf-8")).hexdigest()
    return f"{policy}:{scope}:{raw}"


async def ensure_ttl_index(db: AsyncIOMotorDatabase) -> None:
    """Create the expiry index once per database (idempotent under races)."""
    if db.name in _INDEX_READY:
        return
    await db[RATE_LIMIT_COLLECTION].create_index(
        "expire_at", expireAfterSeconds=0, name="rate_limit_expiry"
    )
    _INDEX_READY.add(db.name)


async def incr_window(
    db: AsyncIOMotorDatabase,
    key: str,
    *,
    limit: int,
    window_seconds: int,
    now: datetime | None = None,
) -> RateLimitDecision:
    """Atomically increment the current window and report whether it is allowed.

    ``$inc`` is applied inside ``findOneAndUpdate``, so concurrent callers can
    never lose an update. Rejected calls still consume their token, which is a
    deliberate penalty for hammering an endpoint. ``now`` is injectable for
    deterministic window-boundary tests.
    """
    if limit < 1 or window_seconds < 1:
        raise ValueError("limit and window_seconds must be positive")
    now = now or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    bucket = int(now.timestamp()) // window_seconds
    bucket_start = bucket * window_seconds
    bucket_end = bucket_start + window_seconds
    doc_id = f"{key}:{bucket}"

    await ensure_ttl_index(db)
    doc = await db[RATE_LIMIT_COLLECTION].find_one_and_update(
        {"_id": doc_id},
        {
            "$inc": {"count": 1},
            "$setOnInsert": {
                "created_at": now.isoformat(),
                "expire_at": datetime.fromtimestamp(bucket_end, tz=UTC),
            },
        },
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    count = int((doc or {}).get("count") or 0)
    allowed = count <= limit
    reset_after = max(0, math.ceil(bucket_end - now.timestamp()))
    if not allowed:
        log.info(
            "rate_limit_window_exceeded",
            module="limits",
            policy=key.split(":", 1)[0],
            count=count,
            limit=limit,
        )
    return RateLimitDecision(
        allowed=allowed,
        limit=limit,
        count=count,
        remaining=max(0, limit - count),
        retry_after=reset_after if not allowed else 0,
        reset_after=reset_after,
    )
