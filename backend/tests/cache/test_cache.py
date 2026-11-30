"""Cache backends, read-through, and the shared cooldown mirror."""

import time

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.cache import (
    MemoryCache,
    MongoCache,
    get_cache,
    read_through,
)
from app.core.config import get_settings


class _Clock:
    now = 1_000.0


def test_redis_backend_not_implemented(monkeypatch):
    monkeypatch.setattr(get_settings(), "cache_backend", "redis")
    with pytest.raises(NotImplementedError, match="redis backend deferred"):
        get_cache()


async def test_memory_set_get_ttl_expiry(monkeypatch):
    monkeypatch.setattr(time, "monotonic", lambda: _Clock.now)
    cache = MemoryCache()
    await cache.set("greeting", "hello", ttl_s=10)
    assert await cache.get("greeting") == "hello"
    _Clock.now += 11
    assert await cache.get("greeting") is None


async def test_mongo_set_get_delete():
    db = AsyncMongoMockClient()["cache_test"]
    cache = MongoCache(db)
    await cache.set("k", {"n": 1}, ttl_s=60)
    assert await cache.get("k") == {"n": 1}
    await cache.delete("k")
    assert await cache.get("k") is None


async def test_incr_window_counts_and_resets(monkeypatch):
    monkeypatch.setattr(time, "monotonic", lambda: _Clock.now)
    _Clock.now = 5_000.0
    cache = MemoryCache()
    assert await cache.incr_window("chat", 10) == 1
    assert await cache.incr_window("chat", 10) == 2
    _Clock.now += 11
    assert await cache.incr_window("chat", 10) == 1


async def test_read_through_calls_loader_once(monkeypatch):
    monkeypatch.setattr(get_settings(), "cache_backend", "memory")
    calls = 0

    async def loader() -> str:
        nonlocal calls
        calls += 1
        return "loaded"

    key = f"rt-{time.time_ns()}"
    assert await read_through(key, 30, loader) == "loaded"
    assert await read_through(key, 30, loader) == "loaded"
    assert calls == 1
