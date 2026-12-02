"""Durable embedding reindex.

Changing the admin embedding model leaves old vectors in the previous model's space, so
every stored document must be embedded again. The run is persisted in ``app_settings``
(target model, status, cursor, progress) and advanced in bounded steps by the healer
worker, so a restart of the API or the worker only pauses it: the next healer pass
resumes from the saved cursor. Identical re-requests never start a duplicate run.
"""

import time
import uuid
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import select

from app.core.logging import get_logger
from app.db.sqlalchemy import SessionFactory
from app.flags import Flag, is_enabled
from app.llm_access import SYSTEM, get_app_setting, set_app_setting
from app.models.concept import ConceptNodeRow
from app.models.vault import VaultItem
from app.retrieval.contracts import VectorDoc

log = get_logger(__name__)

STATE_KEY = "embedding_reindex"
MAX_ATTEMPTS = 5
PAGE_SIZE = 200
_COLLECTIONS = (("concepts", ConceptNodeRow), ("vault_items", VaultItem))

Status = Literal["pending", "running", "done", "failed", "skipped"]
_RESUMABLE = ("pending", "running")


class ReindexState(BaseModel):
    run_id: str
    target: str  # "<provider>/<model>" the vectors are being rebuilt for
    status: Status
    stored: int = 0
    attempts: int = 0
    error: str | None = None
    cursor: dict | None = None  # {"collection": "concepts" | "vault_items", "after": id | None}
    requested_at: str
    updated_at: str


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def get_reindex_state() -> ReindexState | None:
    raw = await get_app_setting(STATE_KEY)
    if not isinstance(raw, dict):
        return None
    try:
        return ReindexState.model_validate(raw)
    except ValueError:
        return None


async def _save(state: ReindexState) -> None:
    state.updated_at = _now()
    await set_app_setting(STATE_KEY, state.model_dump(mode="json"))


async def request_reindex(target: str, *, force: bool = False) -> ReindexState:
    """Start a reindex for ``target``. An identical request does not start a duplicate:
    the existing run (pending, running, done or skipped) is returned. ``force`` (the
    admin's explicit trigger) always starts a fresh run."""
    current = await get_reindex_state()
    if (
        not force
        and current is not None
        and current.target == target
        and current.status != "failed"
    ):
        return current
    state = ReindexState(
        run_id=str(uuid.uuid4()),
        target=target,
        status="pending",
        requested_at=_now(),
        updated_at=_now(),
    )
    await _save(state)
    log.info("embedding_reindex_requested", module="retrieval", target=target, force=force)
    return state


def _doc(row) -> VectorDoc:
    if hasattr(row, "node_id"):
        return VectorDoc(
            id=f"{row.track_id}:{row.node_id}",
            collection="concepts",
            text=row.name,
            payload={
                "track_id": str(row.track_id),
                "node_id": row.node_id,
                "key": row.key,
                "area": row.area,
                "bar_depth": row.bar_depth,
            },
        )
    return VectorDoc(
        id=str(row.id),
        collection="vault_items",
        text=row.title,
        payload={"user_id": str(row.user_id)},
    )


async def _still_current(state: ReindexState) -> bool:
    """False when a newer run replaced this one while we were working."""
    latest = await get_reindex_state()
    return latest is not None and latest.run_id == state.run_id


async def run_reindex_step(
    *, budget_s: float = 45.0, page_size: int = PAGE_SIZE
) -> ReindexState | None:
    """Advance the saved run for up to ``budget_s`` seconds; progress is saved per page.

    Called by the healer on every pass, so an interrupted run resumes from its cursor.
    Documents are written through the real store: a ``NullStore`` (no admin embedding
    key, Qdrant down) is a failure, never counted as stored.
    """
    from app.retrieval import NullStore, get_store

    state = await get_reindex_state()
    if state is None or state.status in ("done", "skipped"):
        return state
    if state.status == "failed" and state.attempts >= MAX_ATTEMPTS:
        return state
    if not is_enabled(Flag.QDRANT_RETRIEVAL):
        state.status, state.error = "skipped", "retrieval_disabled"
        await _save(state)
        return state

    store = await get_store(SYSTEM)
    if isinstance(store, NullStore):
        state.status, state.error = "failed", "embedding_store_unavailable"
        state.attempts += 1
        await _save(state)
        log.warning("embedding_reindex_unavailable", module="retrieval", attempts=state.attempts)
        return state

    started = time.monotonic()
    state.status, state.error = "running", None
    cursor = state.cursor or {"collection": _COLLECTIONS[0][0], "after": None}
    await _save(state)
    try:
        for index, (name, model) in enumerate(_COLLECTIONS):
            if name != cursor["collection"] and not _later(name, cursor["collection"]):
                continue
            while True:
                if time.monotonic() - started >= budget_s:
                    return state  # still running; the next pass continues
                rows = await _page(
                    model, cursor["after"] if name == cursor["collection"] else None, page_size
                )
                if not rows:
                    break
                await store.upsert([_doc(row) for row in rows], user_id=SYSTEM)
                if not await _still_current(state):
                    return state
                state.stored += len(rows)
                cursor = {"collection": name, "after": str(rows[-1].id)}
                state.cursor = cursor
                await _save(state)
                if len(rows) < page_size:
                    break
            if index + 1 < len(_COLLECTIONS):
                cursor = {"collection": _COLLECTIONS[index + 1][0], "after": None}
                state.cursor = cursor
                await _save(state)
        state.status, state.cursor = "done", None
        await _save(state)
        log.info("embedding_reindex_done", module="retrieval", stored=state.stored)
    except Exception as exc:  # noqa: BLE001 — recorded; the healer retries up to MAX_ATTEMPTS
        if not await _still_current(state):
            return state
        state.status, state.error = "failed", type(exc).__name__
        state.attempts += 1
        await _save(state)
        log.warning(
            "embedding_reindex_failed",
            module="retrieval",
            error_class=type(exc).__name__,
            attempts=state.attempts,
        )
    return state


def _later(name: str, current: str) -> bool:
    order = [item[0] for item in _COLLECTIONS]
    return order.index(name) > order.index(current)


async def _page(model, after: str | None, limit: int) -> list:
    stmt = select(model).order_by(model.id).limit(limit)
    if after is not None:
        stmt = stmt.where(model.id > uuid.UUID(after))
    async with SessionFactory() as db:
        return list((await db.execute(stmt)).scalars().all())
