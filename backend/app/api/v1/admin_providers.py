"""Admin-only provider credential routes (global + per-user overrides).

Uses the same masked response models, catalog validation and redaction helpers
as the user routes in :mod:`app.api.v1.providers`. Router-level dependencies
gate the feature flag before authentication and require an admin account.
"""

from __future__ import annotations

import asyncio
import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.api.v1 import providers as _common
from app.api.v1.schemas.llm_access import AdminOrderIn, OrderEntryIn
from app.core.errors import AppError
from app.db.sqlalchemy import get_db
from app.llm_access import (
    SYSTEM,
    AdminOrderView,
    configurable_providers,
    get_access,
    get_admin_order_view,
    requeue_needs_key,
    save_admin_order,
)
from app.models.user import User
from app.providers import ProviderStatus

router = APIRouter(
    prefix="/admin/providers",
    tags=["admin-providers"],
    dependencies=[Depends(_common.require_provider_feature), Depends(require_admin)],
)


@router.get("/order", response_model=AdminOrderView)
async def get_admin_order():
    """The admin default model order and the embedding model (with the allowed options)."""
    return await get_admin_order_view()


@router.put("/order", response_model=AdminOrderView)
async def put_admin_order(body: AdminOrderIn):
    """Replace the admin default order. A changed embedding model reindexes the vectors."""
    view, embedding_changed = await save_admin_order(
        [item.to_entry() for item in body.entries], body.embedding
    )
    _common.audit("admin_model_order_saved", entries=len(view.entries))
    if embedding_changed:
        _start_reindex()
    return view


@router.post("/order/test", response_model=ProviderStatus)
async def test_admin_order_entry(body: OrderEntryIn):
    """Ping one admin-order entry on the admin keys."""
    return await _common.run_entry_test(SYSTEM, body.to_entry())


@router.get("", response_model=_common.CredentialListOut)
async def list_global_credentials(
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    creds = await backend.list_credentials(db, user_id=None)
    return {
        "credentials": [_common.credential_out(c) for c in creds],
        "configurable_providers": [p.value for p in configurable_providers(is_admin=True)],
    }


@router.put("/{provider}", response_model=_common.CredentialOut)
async def upsert_global_credential(
    provider: str,
    body: _common.CredentialUpsertIn,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    provider_id = _common.validate_provider(backend, provider)
    credential = await _common.build_credential(backend, db, provider_id, body, None)
    cred = await backend.upsert_credential(db, credential=credential, user_id=None)
    _common.audit("provider_key_upserted", provider=provider, scope="global", enabled=body.enabled)
    # A new admin key may unblock stalled jobs of paid users (and admins).
    await _requeue_everyone()
    return _common.credential_out(cred)


@router.delete("/{provider}", response_model=_common.StatusOut)
async def delete_global_credential(
    provider: str,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    provider_id = _common.validate_provider(backend, provider)
    if not await backend.delete_credential(db, user_id=None, provider=provider_id):
        raise AppError(code="credential_not_found", message="Credential not found", status_code=404)
    _common.audit("provider_key_deleted", provider=provider, scope="global")
    return {"status": "deleted"}


@router.post("/{provider}/test", response_model=_common.TestResultOut)
async def test_global_credential(
    provider: str,
    body: _common.TestConnectionIn,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
    probe: Any = Depends(_common.get_connection_probe),
):
    provider_id = _common.validate_provider(backend, provider)
    result = await _common.run_probe(backend, db, probe, provider, provider_id, body, None)
    response = _common.connection_result(provider, result)
    _common.audit("provider_connection_tested", provider=provider, scope="global", ok=response.ok)
    return response


@router.get("/users/{user_id}", response_model=_common.CredentialListOut)
async def list_user_credentials(
    user_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    await _require_known_user(db, user_id)
    creds = await backend.list_credentials(db, user_id=user_id)
    return {"credentials": [_common.credential_out(c) for c in creds]}


@router.put("/users/{user_id}/{provider}", response_model=_common.CredentialOut)
async def upsert_user_credential(
    user_id: uuid.UUID,
    provider: str,
    body: _common.CredentialUpsertIn,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    await _require_known_user(db, user_id)
    provider_id = _common.validate_provider(backend, provider)
    if provider_id.value not in {
        p.value for p in configurable_providers(is_admin=(await get_access(user_id)).is_admin)
    }:
        raise AppError(
            code="provider_admin_only",
            message="This provider can only be configured on an admin account.",
            status_code=422,
        )
    credential = await _common.build_credential(backend, db, provider_id, body, user_id)
    cred = await backend.upsert_credential(db, credential=credential, user_id=user_id)
    _common.audit("provider_key_upserted", provider=provider, scope="user_override")
    await requeue_needs_key(user_id)
    return _common.credential_out(cred)


@router.delete("/users/{user_id}/{provider}", response_model=_common.StatusOut)
async def delete_user_credential(
    user_id: uuid.UUID,
    provider: str,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    await _require_known_user(db, user_id)
    provider_id = _common.validate_provider(backend, provider)
    if not await backend.delete_credential(db, user_id=user_id, provider=provider_id):
        raise AppError(code="credential_not_found", message="Credential not found", status_code=404)
    _common.audit("provider_key_deleted", provider=provider, scope="user_override")
    return {"status": "deleted"}


async def _require_known_user(db: AsyncSession, user_id: uuid.UUID) -> None:
    if await db.get(User, user_id) is None:
        raise AppError(code="user_not_found", message="User not found", status_code=404)


async def _requeue_everyone() -> None:
    """Resume stalled jobs of every owner who resolves a model now; never fails the save."""
    try:
        await requeue_needs_key()
    except Exception as exc:  # noqa: BLE001 — the key is saved; the next admin save retries
        _common.log.warning("needs_key_requeue_all_failed", error_class=type(exc).__name__)


_reindex_tasks: set[asyncio.Task] = set()


def _start_reindex() -> None:
    """Re-embed every stored vector after the embedding model changed (background)."""

    async def _run() -> None:
        from app.retrieval import reindex_all

        try:
            stored = await reindex_all()
            _common.log.info("embedding_reindex_done", module="providers", stored=stored)
        except Exception as exc:  # noqa: BLE001 — logged; an admin can change the model again
            _common.log.warning("embedding_reindex_failed", error_class=type(exc).__name__)

    task = asyncio.get_running_loop().create_task(_run())
    _reindex_tasks.add(task)
    task.add_done_callback(_reindex_tasks.discard)
