"""Model cooldowns. The in-process mirror is fast; Mongo is the source of truth."""

import asyncio
import os
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime, timedelta

from app.core.logging import get_logger

log = get_logger(__name__)

_process_mirror: dict[str, float] = {}
_override: ContextVar[dict[str, float] | None] = ContextVar(
    "cooldown_mirror_override", default=None
)
_db_override: ContextVar[object | None] = ContextVar("cooldown_db_override", default=None)


def _mirror() -> dict[str, float]:
    current = _override.get()
    return _process_mirror if current is None else current


def note_cooldown(model: str, seconds: float) -> None:
    _mirror()[model] = time.monotonic() + max(0.0, seconds)


def peek_cooldown(model: str) -> float:
    """In-process remaining time. Does not touch Mongo."""
    return max(0.0, _mirror().get(model, 0.0) - time.monotonic())


def clear_cooldown_mirror() -> None:
    _mirror().clear()


@contextmanager
def isolated_cooldown_mirror():
    """Empty mirror for this context, so the next read has to use Mongo."""
    token = _override.set({})
    try:
        yield
    finally:
        _override.reset(token)


@contextmanager
def use_cooldown_db(db):
    token = _db_override.set(db)
    try:
        yield
    finally:
        _db_override.reset(token)


def _database():
    override = _db_override.get()
    if override is not None:
        return override
    from app.db.mongo import get_mongo_db

    return get_mongo_db()


async def _ensure_ttl(db) -> None:
    await db.llm_cooldowns.create_index("until", expireAfterSeconds=0)


async def set_cooldown(model: str, seconds: float) -> None:
    note_cooldown(model, seconds)
    until = datetime.now(UTC) + timedelta(seconds=max(0.0, seconds))
    db = _database()
    await _ensure_ttl(db)
    await db.llm_cooldowns.update_one(
        {"_id": model},
        {"$set": {"until": until, "model": model}},
        upsert=True,
    )


async def cooldown_remaining(model: str) -> float:
    local = peek_cooldown(model)
    if local > 0:
        return local
    doc = await _database().llm_cooldowns.find_one({"_id": model})
    if not doc or doc.get("until") is None:
        return 0.0
    until = doc["until"]
    if until.tzinfo is None:
        until = until.replace(tzinfo=UTC)
    remaining = (until - datetime.now(UTC)).total_seconds()
    if remaining <= 0:
        return 0.0
    note_cooldown(model, remaining)
    return remaining


def schedule_cooldown_persist(model: str, seconds: float) -> None:
    """Best-effort share with other replicas. Never raises into the LLM call.

    Skipped under pytest: the gateway suite cools models constantly, and those
    tests assert the in-process mirror. Cache tests call     `set_cooldown` directly.
    """
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return

    async def _persist() -> None:
        try:
            await set_cooldown(model, seconds)
        except Exception as exc:
            log.warning(
                "cooldown_persist_failed",
                module="cache",
                model=model,
                error_class=exc.__class__.__name__,
            )

    loop.create_task(_persist())
