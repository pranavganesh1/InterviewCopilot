"""Admin-only provider credential routes (global + per-user overrides).

Uses the same masked response models, catalog validation and redaction helpers
as the user routes in :mod:`app.api.v1.providers`. Router-level dependencies
gate the feature flag before authentication and require an admin account.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_admin
from app.api.v1 import providers as _common
from app.core.errors import AppError
from app.db.sqlalchemy import get_db
from app.models.user import User

router = APIRouter(
    prefix="/admin/providers",
    tags=["admin-providers"],
    dependencies=[Depends(_common.require_provider_feature), Depends(require_admin)],
)


@router.get("", response_model=_common.CredentialListOut)
async def list_global_credentials(
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    creds = await backend.list_credentials(db, user_id=None)
    return {"credentials": [_common.credential_out(c) for c in creds]}


@router.put("/{provider}", response_model=_common.CredentialOut)
async def upsert_global_credential(
    provider: str,
    body: _common.CredentialUpsertIn,
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(_common.get_provider_backend),
):
    provider_id = _common.validate_provider(backend, provider)
    key = await _common.resolve_upsert_key(
        backend, db, provider_id, body.api_key, None
    )
    credential = backend.ProviderCredential(
        provider=provider_id,
        api_key=key,
        model_alias=body.model_alias,
        enabled=body.enabled,
    )
    cred = await backend.upsert_credential(db, credential=credential, user_id=None)
    _common.audit("provider_key_upserted", provider=provider, scope="global", enabled=body.enabled)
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
    if body.api_key:
        key = _common.validate_key(backend, provider_id, body.api_key)
    else:
        key = await backend.load_secret(db, user_id=None, provider=provider_id)
        if not key:
            raise AppError(
                code="credential_not_found", message="Credential not found", status_code=404
            )
    result = await probe(provider=provider, api_key=key)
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
    key = await _common.resolve_upsert_key(
        backend, db, provider_id, body.api_key, user_id
    )
    credential = backend.ProviderCredential(
        provider=provider_id,
        api_key=key,
        model_alias=body.model_alias,
        enabled=body.enabled,
    )
    cred = await backend.upsert_credential(db, credential=credential, user_id=user_id)
    _common.audit("provider_key_upserted", provider=provider, scope="user_override")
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
