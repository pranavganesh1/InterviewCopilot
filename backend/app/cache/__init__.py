"""Pluggable cache. Redis is deferred and raises at construction."""

from collections.abc import Awaitable, Callable

from app.cache._backend import CacheBackend
from app.cache._cooldowns import (
    clear_cooldown_mirror,
    cooldown_remaining,
    isolated_cooldown_mirror,
    note_cooldown,
    peek_cooldown,
    schedule_cooldown_persist,
    set_cooldown,
    use_cooldown_db,
)
from app.cache._locks import advisory_lock, session_lock
from app.cache._memory import MemoryCache
from app.cache._mongo import MongoCache
from app.cache.contracts import CacheBackendName
from app.core.config import get_settings

_memory = MemoryCache()


def get_cache() -> CacheBackend:
    backend = get_settings().cache_backend
    if backend == CacheBackendName.redis.value:
        raise NotImplementedError("redis backend deferred; see spec §12")
    if backend == CacheBackendName.memory.value:
        return _memory
    from app.db.mongo import get_mongo_db

    return MongoCache(get_mongo_db())


async def read_through[T](key: str, ttl_s: int, loader: Callable[[], Awaitable[T]]) -> T:
    cache = get_cache()
    cached = await cache.get(key)
    if cached is not None:
        return cached
    value = await loader()
    await cache.set(key, value, ttl_s)
    return value


__all__ = [
    "CacheBackend",
    "CacheBackendName",
    "MemoryCache",
    "MongoCache",
    "advisory_lock",
    "clear_cooldown_mirror",
    "cooldown_remaining",
    "get_cache",
    "isolated_cooldown_mirror",
    "note_cooldown",
    "peek_cooldown",
    "read_through",
    "schedule_cooldown_persist",
    "session_lock",
    "set_cooldown",
    "use_cooldown_db",
]
