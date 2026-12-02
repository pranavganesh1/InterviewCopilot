"""User self-service BYOK routes plus the shared provider-route helpers.

The only boundary to the ``app.providers`` package is ``get_provider_backend``:
it lazily imports the public module so this router can be imported even before
that package is installed. Tests override that single dependency with a fake.
No plaintext key is ever returned, logged or used in an error message — only a
``key_hint`` (last four characters) leaves this layer.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.db.sqlalchemy import get_db
from app.llm_access import requeue_needs_key
from app.models.user import User

log = get_logger("providers")


def audit(event: str, **fields: Any) -> None:
    """Emit one safe audit event — module=providers, never a key or response text."""
    log.info(event, module="providers", **fields)


async def require_provider_feature() -> None:
    """Gate every provider route behind PROVIDER_CREDENTIALS_ENABLED.

    ``getattr`` keeps this importable before P1 adds the setting to config; the
    field defaults to enabled, exactly like the spec's local default.
    """
    settings = get_settings()
    if not getattr(settings, "provider_credentials_enabled", True):
        raise AppError(code="not_found", message="Not Found", status_code=404)


router = APIRouter(
    prefix="/providers",
    tags=["providers"],
    dependencies=[Depends(require_provider_feature)],
)


class CredentialOut(BaseModel):
    """Masked credential view — deliberately has no key/encrypted_key field."""

    provider: str
    key_hint: str
    model_alias: str | None = None
    enabled: bool = True
    created_at: str | None = None
    updated_at: str | None = None


class CredentialListOut(BaseModel):
    credentials: list[CredentialOut]


class CredentialUpsertIn(BaseModel):
    # Omit to keep the stored key while changing the alias or enabled flag.
    api_key: str | None = Field(default=None, min_length=1, max_length=4096)
    model_alias: str | None = Field(default=None, max_length=128)
    enabled: bool = True


class TestConnectionIn(BaseModel):
    """Test a supplied key, or (when omitted) the stored key for this scope."""

    api_key: str | None = Field(default=None, max_length=4096)
    model_alias: str | None = Field(default=None, max_length=128)
    enabled: bool = True


class TestResultOut(BaseModel):
    provider: str
    ok: bool
    error_label: str | None = None


class StatusOut(BaseModel):
    status: str


def get_provider_backend() -> Any:
    """Return the public ``app.providers`` module (lazy, single import point)."""
    from app import providers as public_providers  # noqa: PLC0415

    return public_providers


def validate_provider(backend: Any, provider: str) -> Any:
    """Resolve a path id to the catalog's ProviderId enum, or raise 404."""
    try:
        return backend.ProviderId(provider)
    except ValueError:
        # Generic message: never echo the submitted value back to the client.
        raise AppError(
            code="provider_not_found", message="Unknown provider", status_code=404
        ) from None


def validate_key(backend: Any, provider_id: Any, api_key: str) -> str:
    """Accept only keys carrying one of the catalog's expected prefixes."""
    key = (api_key or "").strip()
    try:
        meta = backend.get_provider(provider_id)
        prefixes = tuple(meta.key_prefixes)
    except KeyError:
        raise AppError(
            code="provider_not_found", message="Unknown provider", status_code=404
        ) from None
    if not key or not any(key.startswith(prefix) for prefix in prefixes):
        raise AppError(
            code="invalid_key_prefix",
            message="API key format is invalid for this provider",
            status_code=422,
        )
    return key


async def resolve_upsert_key(
    backend: Any, db: AsyncSession, provider_id: Any, api_key: str | None, user_id: Any
) -> str:
    """The validated new key, or the stored one for this scope when omitted."""
    if api_key is not None:
        return validate_key(backend, provider_id, api_key)
    stored = await backend.load_secret(db, user_id=user_id, provider=provider_id)
    if not stored:
        # Nothing to keep: a first save must supply a key.
        raise RequestValidationError(
            [{"type": "missing", "loc": ("body", "api_key"), "msg": "Field required"}]
        )
    return stored


_SAFE_LABEL = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]{0,63}$")


def safe_error_label(value: Any) -> str:
    """Reduce a provider failure to a class name — never response text."""
    if isinstance(value, str):
        candidate = value.strip()
        if _SAFE_LABEL.fullmatch(candidate):
            return candidate
    return "ConnectionError"


def _timestamp(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def credential_out(cred: Any) -> CredentialOut:
    """Copy only masked fields off a backend credential object."""
    return CredentialOut(
        provider=str(getattr(cred, "provider", "")),
        key_hint=str(getattr(cred, "key_hint", "")),
        model_alias=getattr(cred, "model_alias", None),
        enabled=bool(getattr(cred, "enabled", True)),
        created_at=_timestamp(getattr(cred, "created_at", None)),
        updated_at=_timestamp(getattr(cred, "updated_at", None)),
    )


class ProbeResult:
    """Outcome of a connection check — carries only an ok flag and class label."""

    def __init__(self, ok: bool, error_label: str | None = None) -> None:
        self.ok = ok
        self.error_label = error_label


# Endpoints that require authentication (OpenRouter and NVIDIA serve their model
# lists publicly, so those would accept any key). No key is sent in a URL (so it cannot leak
# into an exception message or a proxy log) — credentials travel in headers.
_PROBE_URLS = {
    "groq": "https://api.groq.com/openai/v1/models",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/models",
    "openrouter": "https://openrouter.ai/api/v1/key",
    "nim": "https://integrate.api.nvidia.com/v1/chat/completions",
}
_PROBE_TIMEOUT_S = 3.0
# NVIDIA has no read-only authenticated endpoint: send a one-token completion.
_NIM_PROBE_TIMEOUT_S = 20.0
_NIM_PROBE_BODY = {
    "model": "nvidia/nemotron-3.5-lightning-30b-a3b",
    "messages": [{"role": "user", "content": "hi"}],
    "max_tokens": 1,
}


def _probe_headers(provider: str, api_key: str) -> dict[str, str]:
    # Google rejects API keys sent as a Bearer token (401), so Gemini gets only
    # its own header; every other provider uses standard Bearer auth.
    if provider == "gemini":
        return {"x-goog-api-key": api_key}
    return {"Authorization": f"Bearer {api_key}"}


async def probe_connection(provider: str, api_key: str) -> ProbeResult:
    """Short, read-only provider check. Never returns provider response text."""
    import httpx  # noqa: PLC0415

    url = _PROBE_URLS.get(provider)
    if url is None:
        return ProbeResult(False, "ProviderError")
    try:
        timeout = _NIM_PROBE_TIMEOUT_S if provider == "nim" else _PROBE_TIMEOUT_S
        async with httpx.AsyncClient(timeout=timeout) as client:
            headers = _probe_headers(provider, api_key)
            if provider == "nim":
                response = await client.post(url, headers=headers, json=_NIM_PROBE_BODY)
            else:
                response = await client.get(url, headers=headers)
    except Exception as exc:  # noqa: BLE001 — label is class name only
        return ProbeResult(False, safe_error_label(exc.__class__.__name__))
    if 200 <= response.status_code < 300:
        return ProbeResult(True)
    if response.status_code in (401, 403):
        return ProbeResult(False, "AuthenticationError")
    return ProbeResult(False, "HTTPStatusError")


def get_connection_probe() -> Any:
    """Indirection so tests can replace network calls with a deterministic stub."""
    return probe_connection


def connection_result(provider: str, result: Any) -> TestResultOut:
    ok = bool(getattr(result, "ok", result))
    return TestResultOut(
        provider=provider,
        ok=ok,
        error_label=None if ok else safe_error_label(getattr(result, "error_label", None)),
    )


@router.get("/me", response_model=CredentialListOut)
async def list_my_credentials(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
):
    creds = await backend.list_credentials(db, user_id=user.id)
    return {"credentials": [credential_out(c) for c in creds]}


@router.put("/me/{provider}", response_model=CredentialOut)
async def upsert_my_credential(
    provider: str,
    body: CredentialUpsertIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
):
    provider_id = validate_provider(backend, provider)
    key = await resolve_upsert_key(backend, db, provider_id, body.api_key, user.id)
    credential = backend.ProviderCredential(
        provider=provider_id,
        api_key=key,
        model_alias=body.model_alias,
        enabled=body.enabled,
    )
    cred = await backend.upsert_credential(db, credential=credential, user_id=user.id)
    audit("provider_key_upserted", provider=provider, scope="user", enabled=body.enabled)
    # A new key may unblock jobs that stopped at needs_key (briefs, graphs, reports).
    try:
        await requeue_needs_key(user.id)
    except Exception as exc:  # noqa: BLE001 — the key is saved; jobs resume on the next save
        log.warning("needs_key_requeue_failed", error_class=type(exc).__name__)
    return credential_out(cred)


@router.delete("/me/{provider}", response_model=StatusOut)
async def delete_my_credential(
    provider: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
):
    provider_id = validate_provider(backend, provider)
    if not await backend.delete_credential(db, user_id=user.id, provider=provider_id):
        raise AppError(code="credential_not_found", message="Credential not found", status_code=404)
    audit("provider_key_deleted", provider=provider, scope="user")
    return {"status": "deleted"}


@router.post("/me/{provider}/test", response_model=TestResultOut)
async def test_my_credential(
    provider: str,
    body: TestConnectionIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
    probe: Any = Depends(get_connection_probe),
):
    provider_id = validate_provider(backend, provider)
    if body.api_key:
        key = validate_key(backend, provider_id, body.api_key)
    else:
        key = await backend.load_secret(db, user_id=user.id, provider=provider_id)
        if not key:
            raise AppError(
                code="credential_not_found", message="Credential not found", status_code=404
            )
    result = await probe(provider=provider, api_key=key)
    response = connection_result(provider, result)
    audit("provider_connection_tested", provider=provider, scope="user", ok=response.ok)
    return response
