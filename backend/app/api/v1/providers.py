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
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.v1.schemas.llm_access import OrderEntryIn, OrderIn
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import get_logger
from app.db.sqlalchemy import get_db
from app.llm_access import (
    OrderView,
    configurable_providers,
    get_access,
    get_user_order_view,
    requeue_needs_key,
    resolve_single,
    save_user_order,
)
from app.models.user import User
from app.providers import ProviderStatus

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
    base_url: str | None = None
    model_alias: str | None = None
    enabled: bool = True
    created_at: str | None = None
    updated_at: str | None = None


class CredentialListOut(BaseModel):
    credentials: list[CredentialOut]
    # Decided by the backend: the providers this caller may save a credential for.
    configurable_providers: list[str] = []


class CredentialUpsertIn(BaseModel):
    # Omit to keep the stored key while changing the alias or enabled flag.
    api_key: str | None = Field(default=None, min_length=1, max_length=4096)
    # Only for the ``local`` provider (an OpenAI-compatible server): required there.
    base_url: str | None = Field(default=None, max_length=1024)
    model_alias: str | None = Field(default=None, max_length=128)
    enabled: bool = True


class TestConnectionIn(BaseModel):
    """Test a supplied key, or (when omitted) the stored key for this scope."""

    api_key: str | None = Field(default=None, max_length=4096)
    base_url: str | None = Field(default=None, max_length=1024)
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


async def build_credential(
    backend: Any, db: AsyncSession, provider_id: Any, body: Any, user_id: Any
) -> Any:
    """The credential to store for an upsert body, validated for its provider.

    Hosted providers need a key (omitted = keep the stored one) and reject ``base_url``.
    ``local`` needs a base URL (omitted = keep) and takes an optional key.
    """
    is_local = str(getattr(provider_id, "value", provider_id)) == "local"
    if not is_local:
        if body.base_url is not None:
            raise AppError(
                code="base_url_not_supported",
                message="A base URL is only supported for the local provider",
                status_code=422,
            )
        key = await resolve_upsert_key(backend, db, provider_id, body.api_key, user_id)
        return backend.ProviderCredential(
            provider=provider_id,
            api_key=key,
            model_alias=body.model_alias,
            enabled=body.enabled,
        )
    key = (
        body.api_key.strip()
        if body.api_key is not None
        else await backend.load_secret(db, user_id=user_id, provider=provider_id)
    )
    base_url = body.base_url
    if base_url is None:
        base_url = await backend.load_base_url(db, user_id=user_id, provider=provider_id)
    try:
        return backend.ProviderCredential(
            provider=provider_id,
            api_key=key or None,
            base_url=base_url,
            model_alias=body.model_alias,
            enabled=body.enabled,
        )
    except ValidationError:
        raise AppError(
            code="invalid_base_url",
            message="A base URL starting with http:// or https:// is required",
            status_code=422,
        ) from None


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
        base_url=getattr(cred, "base_url", None),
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


async def probe_connection(
    provider: str, api_key: str | None, base_url: str | None = None
) -> ProbeResult:
    """Short, read-only provider check. Never returns provider response text."""
    import httpx  # noqa: PLC0415

    if provider == "local":
        return await _probe_local(base_url, api_key)
    url = _PROBE_URLS.get(provider)
    if url is None or not api_key:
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


async def _probe_local(base_url: str | None, api_key: str | None) -> ProbeResult:
    """List the models of an OpenAI-compatible server; a key is sent only when stored."""
    import httpx  # noqa: PLC0415

    if not base_url:
        return ProbeResult(False, "ProviderError")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        async with httpx.AsyncClient(timeout=_PROBE_TIMEOUT_S) as client:
            response = await client.get(f"{base_url.rstrip('/')}/models", headers=headers)
    except Exception as exc:  # noqa: BLE001 — label is class name only
        return ProbeResult(False, safe_error_label(exc.__class__.__name__))
    if 200 <= response.status_code < 300:
        return ProbeResult(True)
    if response.status_code in (401, 403):
        return ProbeResult(False, "AuthenticationError")
    return ProbeResult(False, "HTTPStatusError")


async def run_probe(
    backend: Any,
    db: AsyncSession,
    probe: Any,
    provider: str,
    provider_id: Any,
    body: Any,
    user_id: Any,
) -> Any:
    """Probe a supplied (or stored) credential for one scope; never returns provider text."""
    if provider == "local":
        key = body.api_key or await backend.load_secret(db, user_id=user_id, provider=provider_id)
        base_url = body.base_url or await backend.load_base_url(
            db, user_id=user_id, provider=provider_id
        )
        if not base_url:
            raise AppError(
                code="credential_not_found", message="Credential not found", status_code=404
            )
        if not base_url.lower().startswith(("http://", "https://")):
            raise AppError(
                code="invalid_base_url",
                message="A base URL starting with http:// or https:// is required",
                status_code=422,
            )
        return await probe(provider=provider, api_key=key, base_url=base_url)
    if body.api_key:
        key = validate_key(backend, provider_id, body.api_key)
    else:
        key = await backend.load_secret(db, user_id=user_id, provider=provider_id)
        if not key:
            raise AppError(
                code="credential_not_found", message="Credential not found", status_code=404
            )
    return await probe(provider=provider, api_key=key)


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


async def _require_configurable(user: User, provider_id: Any) -> None:
    """Refuse a provider this user may not configure (``local`` is admin-only)."""
    access = await get_access(user.id)
    allowed = configurable_providers(is_admin=access.is_admin)
    if str(getattr(provider_id, "value", provider_id)) not in {p.value for p in allowed}:
        raise AppError(
            code="provider_admin_only",
            message="This provider can only be configured by an admin.",
            status_code=403,
        )


@router.get("/me", response_model=CredentialListOut)
async def list_my_credentials(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
):
    creds = await backend.list_credentials(db, user_id=user.id)
    access = await get_access(user.id)
    return {
        "credentials": [credential_out(c) for c in creds],
        "configurable_providers": [
            p.value for p in configurable_providers(is_admin=access.is_admin)
        ],
    }


@router.get("/me/order", response_model=OrderView)
async def get_my_order(user: User = Depends(get_current_user)):
    """The user's model order plus decided facts: which providers they may select, whether
    the admin default applies, and whether a model is usable right now."""
    return await get_user_order_view(user.id)


@router.put("/me/order", response_model=OrderView)
async def put_my_order(body: OrderIn, user: User = Depends(get_current_user)):
    """Replace the user's model order; their stalled background jobs resume."""
    view = await save_user_order(user.id, [item.to_entry() for item in body.entries])
    audit("model_order_saved", scope="user", entries=len(view.entries))
    return view


@router.post("/me/order/test", response_model=ProviderStatus)
async def test_my_order_entry(body: OrderEntryIn, user: User = Depends(get_current_user)):
    """Send a one-line prompt through the real resolution for this single entry."""
    return await run_entry_test(user.id, body.to_entry())


async def run_entry_test(owner: Any, entry: Any) -> ProviderStatus:
    """Resolve one entry for ``owner`` and ping it. Reports ok or an error class only."""
    from app.gateway.llm import LLMGatewayError, chat_completion  # noqa: PLC0415

    provider = entry.provider
    resolved = await resolve_single(owner, entry)
    if resolved is None:
        return ProviderStatus(provider=provider, ok=False, error="not_configured")
    try:
        await chat_completion(
            None,
            model="interview-chat",
            messages=[{"role": "user", "content": "Reply with the single word pong."}],
            user_id=owner,
            entries=[resolved],
            max_attempts=1,
            max_tokens=16,
            timeout_s=15.0,
        )
    except LLMGatewayError as exc:
        return ProviderStatus(provider=provider, ok=False, error=exc.cause.value)
    except Exception as exc:  # noqa: BLE001 — class name only, never provider text
        return ProviderStatus(
            provider=provider, ok=False, error=safe_error_label(type(exc).__name__)
        )
    return ProviderStatus(provider=provider, ok=True)


@router.put("/me/{provider}", response_model=CredentialOut)
async def upsert_my_credential(
    provider: str,
    body: CredentialUpsertIn,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    backend: Any = Depends(get_provider_backend),
):
    provider_id = validate_provider(backend, provider)
    await _require_configurable(user, provider_id)
    credential = await build_credential(backend, db, provider_id, body, user.id)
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
    await _require_configurable(user, provider_id)
    result = await run_probe(backend, db, probe, provider, provider_id, body, user.id)
    response = connection_result(provider, result)
    audit("provider_connection_tested", provider=provider, scope="user", ok=response.ok)
    return response
