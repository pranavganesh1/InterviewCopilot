"""Per-concept web notes cached across sessions of a track."""

from __future__ import annotations

import asyncio
from weakref import WeakKeyDictionary

from app.cache import get_cache, read_through
from app.llm_access import get_app_setting
from app.websearch._client import notes_block, search
from app.websearch.contracts import DEFAULT_WEBSEARCH_ENABLED, WEBSEARCH_ENABLED_KEY

_CACHE_TTL_S = 7 * 24 * 3600
_EMPTY_TTL_S = 10 * 60

_LOOP_LOCKS: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[str, asyncio.Lock]] = (
    WeakKeyDictionary()
)


def _inflight_lock(key: str) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    locks = _LOOP_LOCKS.setdefault(loop, {})
    lock = locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        locks[key] = lock
    return lock


def _attr(obj: object, name: str, default: str = "") -> str:
    val = obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)
    return " ".join(str(val or "").split())


async def concept_notes(track: object, node: object) -> tuple[str, list[str]]:
    """Return ``(notes_block, urls)`` for ``(track, node)``, cached per ``track_id:node_id``."""
    if track is None or node is None:
        return "", []
    node_name = _attr(node, "name")
    if not node_name:
        return "", []
    enabled = await get_app_setting(WEBSEARCH_ENABLED_KEY, DEFAULT_WEBSEARCH_ENABLED)
    if isinstance(enabled, bool) and not enabled:
        return "", []

    track_id = _attr(track, "id")
    node_id = _attr(node, "id")
    subject = _attr(track, "subject")
    query = f"{node_name} {subject}".strip()
    cache_key = f"websearch:concept:v1:{track_id}:{node_id}"

    async with _inflight_lock(cache_key):
        loaded_empty = False

        async def _loader() -> dict:
            nonlocal loaded_empty
            hits = await search(query)
            notes = notes_block(hits)
            urls = [hit.url for hit in hits if hit.url]
            if not hits:
                loaded_empty = True
            return {"notes": notes, "urls": urls}

        cached = await read_through(cache_key, _CACHE_TTL_S, _loader)
        if loaded_empty:
            await get_cache().set(cache_key, {"notes": "", "urls": []}, _EMPTY_TTL_S)

    if not isinstance(cached, dict):
        return "", []
    return str(cached.get("notes") or ""), [str(u) for u in (cached.get("urls") or []) if u]
