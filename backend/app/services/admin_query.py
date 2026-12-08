"""Shared query plumbing for admin analytics: TTL cache, indexes and keyset pages."""

import asyncio
import base64
import copy
import inspect
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User

log = structlog.get_logger(module="admin")

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
CACHE_TTL_SECONDS = 30


class _TTLCache:
    def __init__(self, ttl: float = CACHE_TTL_SECONDS, max_entries: int = 64) -> None:
        self._entries: OrderedDict[tuple, tuple[float, dict]] = OrderedDict()
        self._ttl = ttl
        self._max_entries = max_entries

    def get(self, key: tuple) -> dict | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            self._entries.pop(key, None)
            return None
        self._entries.move_to_end(key)
        return value

    def set(self, key: tuple, value: dict) -> None:
        self._entries[key] = (time.monotonic() + self._ttl, value)
        self._entries.move_to_end(key)
        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)

    def clear(self) -> None:
        self._entries.clear()


_TTL_CACHE = _TTLCache()
_INDEXED_DBS: set[str] = set()
_INDEX_LOCK = asyncio.Lock()


def clear_cache() -> None:
    """Drop cached analytics (tests / explicit invalidation)."""
    _TTL_CACHE.clear()


def _external_cache():
    """Use app.cache when it exists; it is absent from this checkout."""
    try:
        from app import cache as app_cache  # type: ignore[attr-defined]
    except ImportError:
        return None
    backend = getattr(app_cache, "cache", None)
    if backend is None or not hasattr(backend, "get") or not hasattr(backend, "set"):
        return None
    return backend


async def get_cached(key: tuple, producer) -> dict:
    """Return a fresh payload on miss, a defensive copy on hit."""
    backend = _external_cache()
    if backend is not None:
        try:
            value = backend.get(key)
            if inspect.isawaitable(value):
                value = await value
            if value is not None:
                return copy.deepcopy(value)
        except Exception as exc:
            log.warning("admin_cache_get_failed", error_class=type(exc).__name__)
    else:
        value = _TTL_CACHE.get(key)
        if value is not None:
            log.debug("admin_cache_hit", cache_key=key[0])
            return copy.deepcopy(value)

    value = await producer()
    if backend is not None:
        try:
            stored = backend.set(key, copy.deepcopy(value), CACHE_TTL_SECONDS)
            if inspect.isawaitable(stored):
                await stored
        except Exception as exc:
            log.warning("admin_cache_set_failed", error_class=type(exc).__name__)
    else:
        _TTL_CACHE.set(key, copy.deepcopy(value))
    return value


async def ensure_indexes(mongo_db: AsyncIOMotorDatabase) -> None:
    """Idempotently create log indexes; called lazily from admin read paths."""
    key = getattr(mongo_db, "name", None) or str(id(mongo_db))
    if key in _INDEXED_DBS:
        return
    async with _INDEX_LOCK:
        if key in _INDEXED_DBS:
            return
        try:
            collection = mongo_db.llm_call_logs
            await collection.create_index("created_at", name="ix_llm_call_logs_created_at")
            await collection.create_index(
                [("user_id", 1), ("created_at", 1)], name="ix_llm_call_logs_user_id_created_at"
            )
            # Legacy log docs attribute the caller at meta.user_id.
            await collection.create_index(
                [("meta.user_id", 1), ("created_at", 1)],
                name="ix_llm_call_logs_meta_user_id_created_at",
            )
            _INDEXED_DBS.add(key)
        except Exception as exc:
            log.warning("admin_index_ensure_failed", error_class=type(exc).__name__)


@dataclass(frozen=True)
class Page:
    limit: int
    cursor: str | None = None


def make_page(limit: int | None, cursor: str | None) -> Page | None:
    """Absent params mean the legacy, unchanged response shape."""
    if limit is None and cursor is None:
        return None
    size = DEFAULT_PAGE_SIZE if limit is None else max(1, min(int(limit), MAX_PAGE_SIZE))
    return Page(limit=size, cursor=cursor)


def encode_user_cursor(user: User) -> str:
    raw = f"{user.created_at.isoformat()}|{user.id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def decode_user_cursor(cursor: str) -> tuple[datetime, uuid.UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        stamp, user_id = base64.urlsafe_b64decode(padded.encode()).decode().split("|", 1)
        return datetime.fromisoformat(stamp), uuid.UUID(user_id)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ValueError("invalid cursor") from exc


async def fetch_users(db: AsyncSession, cursor: str | None, limit: int) -> list[User]:
    """Keyset page (limit + 1 rows so callers can detect another page)."""
    stmt = select(User)
    if cursor:
        stamp, user_id = decode_user_cursor(cursor)
        stmt = stmt.where(
            or_(User.created_at > stamp, and_(User.created_at == stamp, User.id > user_id))
        )
    stmt = stmt.order_by(User.created_at.asc(), User.id.asc()).limit(limit + 1)
    return list((await db.execute(stmt)).scalars().all())
