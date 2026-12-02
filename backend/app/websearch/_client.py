"""SearXNG JSON search client with caching, single-flight coalescing, and safe degrade."""

from __future__ import annotations

import asyncio
import hashlib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from weakref import WeakKeyDictionary

import httpx
import structlog

from app.cache import get_cache, read_through
from app.llm.safety import wrap_untrusted
from app.llm_access import get_app_settings
from app.websearch.contracts import (
    DEFAULT_WEBSEARCH_ENABLED,
    DEFAULT_WEBSEARCH_MAX_RESULTS,
    DEFAULT_WEBSEARCH_URL,
    WEBSEARCH_ENABLED_KEY,
    WEBSEARCH_MAX_RESULTS_KEY,
    WEBSEARCH_URL_KEY,
    WebHit,
)

log = structlog.get_logger(module="websearch")

_TIMEOUT_S = 3.0
_CACHE_TTL_S = 7 * 24 * 3600
_EMPTY_TTL_S = 10 * 60
_MAX_CACHED_HITS = 10
_MAX_TITLE_CHARS = 200
_MAX_SNIPPET_CHARS = 400
_SETTINGS_KEYS = (
    WEBSEARCH_ENABLED_KEY,
    WEBSEARCH_URL_KEY,
    WEBSEARCH_MAX_RESULTS_KEY,
)


class _RefLock:
    __slots__ = ("lock", "waiters")

    def __init__(self) -> None:
        self.lock = asyncio.Lock()
        self.waiters = 0


_LOOP_LOCKS: WeakKeyDictionary[asyncio.AbstractEventLoop, dict[str, _RefLock]] = WeakKeyDictionary()


@asynccontextmanager
async def _inflight(key: str) -> AsyncIterator[None]:
    """Per-key single-flight lock that drops entries once all waiters finish."""
    loop = asyncio.get_running_loop()
    locks = _LOOP_LOCKS.setdefault(loop, {})
    entry = locks.get(key)
    if entry is None:
        entry = _RefLock()
        locks[key] = entry
    entry.waiters += 1
    try:
        async with entry.lock:
            yield
    finally:
        entry.waiters -= 1
        if entry.waiters == 0 and locks.get(key) is entry:
            locks.pop(key, None)


def _normalise_query(query: str) -> str:
    return " ".join((query or "").strip().lower().split())


def _cache_key(normalised_query: str) -> str:
    digest = hashlib.sha256(normalised_query.encode("utf-8")).hexdigest()
    return f"websearch:v1:{digest}"


def _parse_bool(value: object, default: bool) -> bool:
    return value if isinstance(value, bool) else default


def _parse_url(value: object, default: str) -> str:
    if isinstance(value, str) and value.strip().startswith(("http://", "https://")):
        return value.strip().rstrip("/")
    return default


def _parse_max_results(value: object, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(1, min(value, 10))


def _clip(text: str, limit: int) -> str:
    cleaned = " ".join((text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    clipped = cleaned[: max(0, limit - 1)].rstrip()
    return f"{clipped}…" if clipped else ""


def _parse_results(payload: object) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        return []
    hits: list[dict] = []
    for item in raw_results:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        title = _clip(str(item.get("title") or ""), _MAX_TITLE_CHARS)
        snippet = _clip(
            str(item.get("content") or item.get("snippet") or ""),
            _MAX_SNIPPET_CHARS,
        )
        if not url or (not title and not snippet):
            continue
        hits.append(WebHit(title=title or url, url=url, snippet=snippet).model_dump())
        if len(hits) >= _MAX_CACHED_HITS:
            break
    return hits


async def _fetch_searxng(base_url: str, query: str) -> list[dict]:
    async with httpx.AsyncClient(timeout=_TIMEOUT_S) as client:
        resp = await client.get(
            f"{base_url}/search",
            params={"q": query, "format": "json"},
        )
        resp.raise_for_status()
        return _parse_results(resp.json())


async def search(query: str, *, limit: int | None = None) -> list[WebHit]:
    """Query SearXNG for ``query``; returns ``[]`` when disabled or on any error."""
    cleaned = " ".join((query or "").strip().split())
    if not cleaned:
        return []
    try:
        settings = await get_app_settings(_SETTINGS_KEYS)
        enabled = _parse_bool(
            settings.get(WEBSEARCH_ENABLED_KEY, DEFAULT_WEBSEARCH_ENABLED),
            DEFAULT_WEBSEARCH_ENABLED,
        )
        if not enabled:
            return []
        base_url = _parse_url(
            settings.get(WEBSEARCH_URL_KEY, DEFAULT_WEBSEARCH_URL),
            DEFAULT_WEBSEARCH_URL,
        )
        configured_limit = _parse_max_results(
            settings.get(WEBSEARCH_MAX_RESULTS_KEY, DEFAULT_WEBSEARCH_MAX_RESULTS),
            DEFAULT_WEBSEARCH_MAX_RESULTS,
        )
        effective_limit = configured_limit if limit is None else max(1, min(int(limit), 10))

        key = _cache_key(_normalise_query(cleaned))
        async with _inflight(key):
            loaded_empty = False

            async def _loader() -> list[dict]:
                nonlocal loaded_empty
                rows = await _fetch_searxng(base_url, cleaned)
                if not rows:
                    loaded_empty = True
                return rows

            cached = await read_through(key, _CACHE_TTL_S, _loader)
            if loaded_empty:
                await get_cache().set(key, [], _EMPTY_TTL_S)

        hits: list[WebHit] = []
        for row in cached[:effective_limit]:
            if isinstance(row, WebHit):
                hits.append(row)
            elif isinstance(row, dict):
                hits.append(WebHit.model_validate(row))
        return hits
    except Exception as exc:  # noqa: BLE001 — degrade to empty on any failure
        log.warning("websearch_failed", module="websearch", error_class=exc.__class__.__name__)
        return []


def notes_block(hits: list[WebHit], *, max_chars: int = 1500) -> str:
    """Format ``hits`` into a trimmed, ``wrap_untrusted('web', ...)`` block."""
    if not hits or max_chars <= 0:
        return ""
    lines: list[str] = []
    used = 0
    for idx, hit in enumerate(hits, start=1):
        title = " ".join((hit.title or "").split())
        snippet = " ".join((hit.snippet or "").split())
        url = (hit.url or "").strip()
        line = f"{idx}. {title} — {snippet} ({url})" if snippet else f"{idx}. {title} ({url})"
        extra = len(line) + (1 if lines else 0)
        if used + extra > max_chars:
            if not lines:
                clipped = line[: max(0, max_chars - 1)].rstrip()
                if clipped:
                    lines.append(f"{clipped}…" if len(line) > max_chars else clipped)
            break
        lines.append(line)
        used += extra
    if not lines:
        return ""
    return wrap_untrusted("web", "\n".join(lines))
