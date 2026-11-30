"""Process-local cache. Tests freeze `time.monotonic` on this module."""

import time
from typing import Any


class MemoryCache:
    def __init__(self) -> None:
        self._values: dict[str, tuple[Any, float]] = {}
        self._windows: dict[str, list[float]] = {}

    async def get(self, key: str) -> Any | None:
        item = self._values.get(key)
        if item is None:
            return None
        value, expires_at = item
        if time.monotonic() >= expires_at:
            self._values.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: Any, ttl_s: int) -> None:
        self._values[key] = (value, time.monotonic() + ttl_s)

    async def delete(self, key: str) -> None:
        self._values.pop(key, None)

    async def incr_window(self, key: str, window_s: int) -> int:
        now = time.monotonic()
        hits = [stamp for stamp in self._windows.get(key, []) if now - stamp < window_s]
        hits.append(now)
        self._windows[key] = hits
        return len(hits)
