import asyncio
import hashlib
import time
from collections.abc import Callable
from contextvars import ContextVar
from datetime import UTC, datetime
from enum import StrEnum

import httpx
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import get_settings
from app.core.logging import get_logger
from app.gateway._capabilities import capabilities_for, provider_of
from app.gateway.pricing import estimate_cost_usd
from app.llm_access import (
    SYSTEM,
    LlmNotConfigured,
    Owner,
    Purpose,
    ResolvedEntry,
    get_access,
    require_owner,
    resolve_chain,
    resolve_embedding,
)

log = get_logger(__name__)

# ``model`` arguments are call profiles (chat vs structured JSON), not provider routes:
# the provider, model and key always come from the resolved order.
CALL_PROFILES = frozenset({"interview-chat", "structured-json"})

# ``response_format`` may depend on the route that serves the call (a Gemini schema is
# flattened, a Groq one is not), so callers may pass a function of the litellm model.
ResponseFormat = dict | Callable[[str], dict | None] | None

# Set on each successful chat_completion. Interview turns copy this onto
# evaluation_detail so reports can say which model scored the answer.
llm_model_used: ContextVar[str | None] = ContextVar("llm_model_used", default=None)

# Skip a deployment after rate_limited / overloaded / 5xx / timeout.
# Cooldown length follows Retry-After when present (capped), else these defaults.
# The until-map lives in app.cache so replicas can share it.
_COOLDOWN_S = 20.0
_COOLDOWN_MAX_S = 45.0
_SERVER_ERROR_COOLDOWN_S = 12.0
# Why a deployment is cooling — used so we do not bypass Gemini overload cooldowns.
_model_cooldown_cause: dict[str, str] = {}

# Cap concurrent outbound LLM calls in this process (multi-customer safety).
_LLM_CONCURRENCY = 8
_llm_sem = asyncio.Semaphore(_LLM_CONCURRENCY)

# Process-wide HTTP client — avoids TCP/TLS setup on every agent turn.
_shared_client: httpx.AsyncClient | None = None
_shared_client_lock = asyncio.Lock()


async def get_http_client() -> httpx.AsyncClient:
    """Reuse one AsyncClient for LiteLLM calls (keepalive)."""
    global _shared_client
    client = _shared_client
    if client is not None and not client.is_closed:
        return client
    async with _shared_client_lock:
        client = _shared_client
        if client is None or client.is_closed:
            timeout = float(get_settings().llm_client_timeout)
            _shared_client = httpx.AsyncClient(
                timeout=httpx.Timeout(timeout, connect=5.0),
                limits=httpx.Limits(max_keepalive_connections=12, max_connections=24),
            )
        return _shared_client


async def close_http_client() -> None:
    """Shutdown hook — close the shared client cleanly."""
    global _shared_client
    async with _shared_client_lock:
        client = _shared_client
        _shared_client = None
        if client is not None and not client.is_closed:
            await client.aclose()


class LLMCause(StrEnum):
    rate_limited = "rate_limited"
    overloaded = "overloaded"
    model_not_found = "model_not_found"
    auth_failed = "auth_failed"
    schema_rejected = "schema_rejected"
    timeout = "timeout"
    network = "network"
    unknown = "unknown"


class LLMGatewayError(Exception):
    """Raised when the LLM gateway call fails after retries."""

    def __init__(
        self,
        message: str,
        *,
        cause: LLMCause = LLMCause.unknown,
        status_code: int | None = None,
        retry_after_seconds: float | None = None,
        model: str | None = None,
        provider_code: str | None = None,
        key_source: str | None = None,
    ):
        super().__init__(message)
        # "user" or "admin": whose key the failing route used (a user's rejected key is
        # that user's problem, not an operations incident).
        self.key_source = key_source
        self.cause = cause
        self.status_code = status_code
        self.retry_after_seconds = retry_after_seconds
        self.model = model
        self.provider_code = provider_code


def gateway_http_status(exc: LLMGatewayError) -> int:
    """HTTP status for API surfaces that forward LLMGatewayError."""
    cause = getattr(exc.cause, "value", LLMCause.unknown.value)
    if cause == LLMCause.rate_limited.value:
        return 429
    if cause == LLMCause.schema_rejected.value:
        return 422
    if cause == LLMCause.timeout.value:
        return 504
    if cause == LLMCause.auth_failed.value:
        return 503
    return 503


def gateway_error_detail(exc: LLMGatewayError) -> dict:
    """Map gateway failures to safe customer-facing API detail."""
    cause = getattr(exc.cause, "value", LLMCause.unknown.value)
    retry = exc.retry_after_seconds
    if cause == LLMCause.rate_limited.value:
        wait = int(retry) if retry and 1 <= retry <= 90 else 20
        return {
            "message": (f"Temporary request limit reached. Please retry in about {wait} seconds."),
            "cause": cause,
            "retry_after_seconds": wait,
        }
    if cause == LLMCause.overloaded.value:
        wait = int(retry) if retry and 1 <= retry <= 90 else 20
        return {
            "message": (f"Temporary service overload. Please retry in about {wait} seconds."),
            "cause": cause,
            "retry_after_seconds": wait,
        }
    if cause == LLMCause.timeout.value:
        return {
            "message": "The AI took too long to reply. Please try again.",
            "cause": cause,
            "retry_after_seconds": int(retry) if retry else 10,
        }
    if cause == LLMCause.schema_rejected.value:
        return {
            "message": "The AI returned an invalid response. Please try again.",
            "cause": cause,
            "retry_after_seconds": int(retry) if retry else 8,
        }
    if cause == LLMCause.auth_failed.value:
        return {
            "message": "AI provider authentication failed. Check server configuration.",
            "cause": cause,
            "retry_after_seconds": int(retry) if retry else 30,
        }
    if cause == LLMCause.network.value:
        return {
            "message": "Could not reach the AI provider. Check your connection and retry.",
            "cause": cause,
            "retry_after_seconds": int(retry) if retry else 10,
        }
    return {
        "message": "Something went wrong preparing the AI reply. Please retry in a moment.",
        "cause": cause,
        "retry_after_seconds": int(retry) if retry else 15,
    }


# LiteLLM's OpenAI client refuses to start without *some* key. A local server (Ollama,
# LM Studio, vLLM) usually needs none, so a keyless entry sends this inert placeholder.
KEYLESS_PLACEHOLDER = "not-needed"


def request_api_key(entry: ResolvedEntry) -> str | None:
    """The per-request ``api_key`` for a route: the stored key, or the placeholder for a
    keyless entry that has its own ``api_base`` (a local server)."""
    if entry.api_key:
        return entry.api_key
    return KEYLESS_PLACEHOLDER if entry.api_base else None


def _cooldown_key(entry: ResolvedEntry) -> str:
    """Cooldown scope for one route.

    Admin-key routes share one cooldown per model. A user's own key is scoped to that
    key, so one user hitting their personal rate limit never cools the model for
    everyone else (and never for the admin key).
    """
    if entry.source == "admin":
        return entry.litellm_model
    secret = entry.api_key or entry.api_base or ""
    return f"{entry.litellm_model}@{hashlib.sha256(secret.encode()).hexdigest()[:8]}"


async def _apply_budget(
    entries: list[ResolvedEntry],
    *,
    owner: Owner,
    mongo_db: AsyncIOMotorDatabase | None,
) -> list[ResolvedEntry]:
    """Daily budget applies only to spend on admin keys, and never to admins.

    Over the degrade threshold the call moves to the last (cheapest-by-convention)
    entry of the order. An exhausted budget also degrades here: it blocks *new* work
    at the API edge, but a session already in progress must keep going.
    """
    if owner is SYSTEM or not entries or entries[0].source != "admin":
        return entries
    if (await get_access(owner)).is_admin:
        return entries
    from app.llm.budget import apply_budget, budget_state

    state = await budget_state(str(owner), mongo_db)
    if state == "exhausted":
        state = "degrade"
    return apply_budget(entries, state)


def _cooldown_active(model: str) -> bool:
    return _cooldown_remaining(model) > 0


def _cooldown_remaining(model: str) -> float:
    from app.cache import peek_cooldown

    return peek_cooldown(model)


def _set_cooldown(
    model: str,
    seconds: float | None = None,
    *,
    cause: str | None = None,
) -> None:
    from app.cache import note_cooldown, schedule_cooldown_persist

    secs = _COOLDOWN_S if seconds is None else float(seconds)
    secs = max(4.0, min(secs, _COOLDOWN_MAX_S))
    note_cooldown(model, secs)
    schedule_cooldown_persist(model, secs)
    if cause:
        _model_cooldown_cause[model] = cause


def _cooldown_for_error(exc: LLMGatewayError) -> float | None:
    """Seconds to cool a deployment; None = do not cool down."""
    if exc.cause in (LLMCause.rate_limited, LLMCause.overloaded):
        return min(
            max(exc.retry_after_seconds or _COOLDOWN_S, 8.0),
            _COOLDOWN_MAX_S,
        )
    if exc.cause == LLMCause.timeout:
        return 8.0
    if exc.status_code and exc.status_code >= 500:
        return _SERVER_ERROR_COOLDOWN_S
    return None


def clear_model_cooldowns() -> None:
    """Test helper — wipe deployment cooldowns."""
    from app.cache import clear_cooldown_mirror

    clear_cooldown_mirror()
    _model_cooldown_cause.clear()


def _provider_code_from_body(body: object, *, secret: str | None = None) -> str | None:
    """Short provider error code/message. A provider may echo the request's key back in
    its error text, so ``secret`` is scrubbed before the text is truncated or logged."""
    code = _raw_provider_code(body)
    if code and secret:
        code = code.replace(secret, "***")
    return code[:120] if code else None


def _raw_provider_code(body: object) -> str | None:
    if not isinstance(body, dict):
        return None
    err = body.get("error")
    if isinstance(err, dict):
        # Prefer semantic code/type/message over numeric HTTP status strings
        # like "500" so AuthenticationError text can classify as auth_failed.
        for key in ("code", "type", "message", "status"):
            val = err.get(key)
            if isinstance(val, str) and val.strip():
                if key == "status" and val.strip().isdigit():
                    continue
                return val.strip()
        return None
    if isinstance(err, str) and err.strip():
        return err.strip()
    for key in ("code", "type", "status"):
        val = body.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def classify_http_failure(
    status_code: int | None,
    *,
    provider_code: str | None = None,
    exc: BaseException | None = None,
) -> LLMCause:
    code = (provider_code or "").upper()
    text = f"{provider_code or ''} {exc or ''}".lower()
    if status_code == 429 or "RESOURCE_EXHAUSTED" in code or "rate" in text:
        return LLMCause.rate_limited
    if status_code in (503, 529) or "overloaded" in text or "unavailable" in text:
        return LLMCause.overloaded
    if status_code == 404 or "model_not_found" in text or "not_found" in code.lower():
        return LLMCause.model_not_found
    if status_code in (401, 403) or "invalid_api_key" in text or "auth" in text:
        return LLMCause.auth_failed
    # Groq often returns 400 json_validate_failed when response_format JSON
    # cannot be satisfied — treat as schema rejection so structured_completion
    # can retry once without response_format instead of burning NIM/Gemini.
    if (
        (
            status_code == 400
            and any(
                k in text
                for k in (
                    "schema",
                    "additionalproperties",
                    "$ref",
                    "json_schema",
                    "json_validate",
                    "failed_generation",
                    "validate json",
                )
            )
        )
        or "schema" in code.lower()
        or "json_validate" in code.lower()
    ):
        return LLMCause.schema_rejected
    if isinstance(exc, httpx.TimeoutException | TimeoutError) or "timeout" in text:
        return LLMCause.timeout
    if isinstance(exc, httpx.NetworkError | httpx.ConnectError) or "connect" in text:
        return LLMCause.network
    return LLMCause.unknown


def _parse_retry_after(resp: httpx.Response | None) -> float | None:
    if resp is None:
        return None
    raw = resp.headers.get("retry-after")
    if not raw:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


async def _chat_completion_body(
    client: httpx.AsyncClient | None = None,
    *,
    model: str,
    messages: list[dict],
    mongo_db: AsyncIOMotorDatabase | None = None,
    request_id: str | None = None,
    temperature: float | None = None,
    response_format: ResponseFormat = None,
    meta: dict | None = None,
    max_attempts: int = 2,
    max_tokens: int | None = None,
    timeout_s: float | None = None,
    user_id: Owner | None = None,
    purpose: Purpose = "default",
    start_index: int = 0,
    entries: list[ResolvedEntry] | None = None,
) -> str:
    """Call the LiteLLM proxy (OpenAI-compatible) and return the assistant content.

    ``model`` only names the call profile (``interview-chat`` / ``structured-json``).
    The provider, model and key come from ``llm_access.resolve_chain`` (the caller's
    own order, or the admin default): entries are tried in order, each with its own
    per-request ``api_key`` (and ``api_base`` for local models). ``start_index`` skips
    the first entries so the resilience ladder can escalate down the order; ``entries``
    lets a caller that already resolved the chain avoid a second lookup.

    Every successful call is logged to Mongo llm_call_logs (metadata only,
    never full prompts, per spec §7).
    """
    from app.gateway.mock import complete_mock, mock_mode_enabled

    # Every call has an owner: the user's id, or SYSTEM. ``None`` is a bug in the caller.
    owner = require_owner(user_id)
    if mock_mode_enabled(model):
        content = await complete_mock(
            model=model,
            messages=messages,
            mongo_db=mongo_db,
            request_id=request_id,
            meta=meta,
            response_format=response_format(model)
            if callable(response_format)
            else response_format,
        )
        from app.core.metrics import LLM_CALLS

        LLM_CALLS.labels(alias=model, outcome="ok").inc()
        return content

    http = client or await get_http_client()
    resolved = entries if entries is not None else await resolve_chain(owner, purpose=purpose)
    if not resolved:
        raise LlmNotConfigured()
    resolved = list(resolved[min(max(int(start_index), 0), len(resolved) - 1) :])
    resolved = await _apply_budget(resolved, owner=owner, mongo_db=mongo_db)
    chain = [entry.litellm_model for entry in resolved]
    last_error: LLMGatewayError | None = None
    chain_started = time.monotonic()
    total_budget = (
        timeout_s if timeout_s is not None else min(float(get_settings().llm_client_timeout), 28.0)
    )

    causes_seen: list[str] = []
    models_tried: list[str] = []
    models_skipped_cooldown: list[str] = []
    skipped_keys: list[str] = []
    saw_rate_limit = False
    async with _llm_sem:
        for idx, entry in enumerate(resolved):
            candidate = entry.litellm_model
            cooldown_key = _cooldown_key(entry)
            remaining = total_budget - (time.monotonic() - chain_started)
            if remaining < 2.0:
                break
            if _cooldown_active(cooldown_key):
                # Never bypass overload/rate-limit cooldowns — that re-hammered
                # Gemini with HTTP 503 and amplified provider load.
                cool_cause = _model_cooldown_cause.get(cooldown_key, LLMCause.overloaded.value)
                models_skipped_cooldown.append(candidate)
                skipped_keys.append(cooldown_key)
                log.info(
                    "llm_model_cooldown_skip",
                    model=candidate,
                    cause=cool_cause,
                    remaining_seconds=round(_cooldown_remaining(cooldown_key), 1),
                )
                continue
            # Reserve time for later fallbacks so a slow primary cannot burn the budget.
            fallbacks_left = len(chain) - idx - 1
            if timeout_s is None:
                known_timeout = capabilities_for(candidate).timeout_s
                if known_timeout is not None:
                    candidate_timeout = float(known_timeout)
                else:
                    reserve = 4.0 * fallbacks_left
                    usable = max(3.0, remaining - reserve)
                    cap = 9.0 if idx == 0 and fallbacks_left else 10.0
                    candidate_timeout = min(usable, cap)
            else:
                # Explicit budgets (resume / feedback / track authoring) need the
                # primary to finish — the 9s cap was aborting Groq mid-generation
                # and then burning dead NIM + overloaded Gemini.
                reserve = min(15.0, 7.0 * fallbacks_left) if fallbacks_left else 0.0
                candidate_timeout = max(5.0, remaining - reserve)
            models_tried.append(candidate)
            try:
                content = await _chat_once(
                    http,
                    timeout_s=candidate_timeout,
                    model=candidate,
                    messages=messages,
                    mongo_db=mongo_db,
                    request_id=request_id,
                    temperature=temperature,
                    response_format=(
                        response_format(candidate) if callable(response_format) else response_format
                    ),
                    meta={
                        **(meta or {}),
                        "user_id": ((meta or {}).get("user_id") if owner is SYSTEM else str(owner)),
                        "model_index": idx + max(0, start_index),
                    },
                    max_attempts=max_attempts,
                    max_tokens=max_tokens,
                    api_key=request_api_key(entry),
                    api_base=entry.api_base,
                    # Only spend on the admin's keys counts toward the daily budget;
                    # a user's own key is their own money (spec 1.1).
                    count_budget=entry.source == "admin",
                )
            except LLMGatewayError as exc:
                exc.key_source = entry.source
                last_error = exc
                causes_seen.append(exc.cause.value)
                cool = _cooldown_for_error(exc)
                if cool is not None:
                    _set_cooldown(cooldown_key, cool, cause=exc.cause.value)
                log.warning(
                    "llm_model_failed",
                    model=candidate,
                    cause=exc.cause.value,
                    status_code=exc.status_code,
                    provider_code=exc.provider_code,
                    retry_after_seconds=exc.retry_after_seconds,
                    cooldown_seconds=cool,
                    attempt=idx + 1,
                    elapsed_ms=int((time.monotonic() - chain_started) * 1000),
                    error=str(exc)[:200],
                )
                # structured_completion retries once without response_format.
                # Do not burn Gemini on a primary json_validate / schema miss.
                if exc.cause == LLMCause.schema_rejected:
                    raise
                # After the first rate-limit, allow at most one more provider —
                # do not fan out to every fallback in the same customer request.
                if exc.cause == LLMCause.rate_limited:
                    if saw_rate_limit:
                        break
                    saw_rate_limit = True
                elif saw_rate_limit and exc.status_code and exc.status_code >= 500:
                    break
                # Primary timed out / failed: skip a Gemini already in overload cooldown
                # (handled by the cooldown check at the top of the next iteration).
                # Auth / not-found / other: try next without burning extra sleeps.
                continue
            llm_model_used.set(candidate)
            log.info(
                "llm_chat_ok",
                model=candidate,
                fallback_index=idx,
                models_tried=len(models_tried),
                elapsed_ms=int((time.monotonic() - chain_started) * 1000),
            )
            from app.core.metrics import LLM_CALLS

            LLM_CALLS.labels(alias=entry.provider, outcome="ok").inc()
            return content

    if not models_tried and models_skipped_cooldown:
        wait = max((_cooldown_remaining(k) for k in skipped_keys), default=_COOLDOWN_S)
        wait = min(max(wait, 8.0), _COOLDOWN_MAX_S)
        skipped_causes = [
            _model_cooldown_cause.get(k, LLMCause.overloaded.value) for k in skipped_keys
        ]
        if LLMCause.rate_limited.value in skipped_causes:
            preferred = LLMCause.rate_limited
        else:
            preferred = LLMCause.overloaded
        log.warning(
            "llm_chain_cooling",
            models_skipped=models_skipped_cooldown,
            final_cause=preferred.value,
            retry_after_seconds=wait,
        )
        raise LLMGatewayError(
            "LLM providers temporarily cooling down",
            cause=preferred,
            retry_after_seconds=wait,
        )

    err = last_error or LLMGatewayError("LLM gateway call failed", cause=LLMCause.unknown)
    # Prefer the most actionable cause when the chain mixed failures.
    if causes_seen:
        if LLMCause.rate_limited.value in causes_seen:
            preferred = LLMCause.rate_limited
        elif LLMCause.overloaded.value in causes_seen:
            preferred = LLMCause.overloaded
        elif LLMCause.timeout.value in causes_seen:
            preferred = LLMCause.timeout
        elif LLMCause.schema_rejected.value in causes_seen:
            preferred = LLMCause.schema_rejected
        else:
            preferred = err.cause
        if preferred != err.cause:
            err = LLMGatewayError(
                str(err),
                cause=preferred,
                status_code=err.status_code,
                retry_after_seconds=err.retry_after_seconds or 20.0,
                model=err.model,
                provider_code=err.provider_code,
                key_source=err.key_source,
            )
    log.warning(
        "llm_chain_exhausted",
        causes=causes_seen,
        models_tried=models_tried,
        final_cause=err.cause.value,
        retry_after_seconds=err.retry_after_seconds,
        elapsed_ms=int((time.monotonic() - chain_started) * 1000),
    )
    raise err


# Reasoning models spend hidden thinking tokens out of max_tokens, which cut JSON
# answers off mid-object. Groq is excluded: its rate limit counts max_tokens.
_REASONING_HEADROOM = 4096
_REASONING_PROVIDERS = ("gemini", "openrouter")


def generation_params(model: str, max_tokens: int | None) -> dict:
    """Provider-specific token cap and reasoning controls for one deployment."""
    provider = provider_of(model)
    params: dict = {}
    if max_tokens is not None:
        headroom = _REASONING_HEADROOM if provider in _REASONING_PROVIDERS else 0
        params["max_tokens"] = max_tokens + headroom
    if provider == "gemini":
        # Keep interview turns inside their latency budget.
        params["reasoning_effort"] = "low"
    return params


def _token_count(value: object) -> int | None:
    # Reject malformed values rather than interpreting an omitted or invalid count as free.
    return value if type(value) is int and 0 <= value <= 2**62 - 1 else None


async def _meter_response(
    *,
    model: str,
    operation: str,
    usage: object,
    latency_ms: int,
    count_budget: bool,
    meta: dict | None,
    mongo_db: AsyncIOMotorDatabase | None = None,
    request_id: str | None = None,
) -> None:
    """Record a completed upstream request independently of downstream validation.

    Neither a failed telemetry write nor an invalid counter can turn an already
    successful inference into an expensive retry. Exclude prompts and arbitrary
    metadata from storage, including any caller-supplied credentials.
    """
    from app.llm.budget import bind_usage_db, record_usage

    usage = usage if isinstance(usage, dict) else {}
    inputs = _token_count(usage.get("prompt_tokens"))
    outputs = 0 if operation == "embedding" else _token_count(usage.get("completion_tokens"))
    total = _token_count(usage.get("total_tokens"))
    if inputs is not None and outputs is not None and total is None:
        total = inputs + outputs
    # Chat rates cannot be applied to cloud embeddings. There are no configured
    # embedding rates yet. Local inference has zero external provider charges.
    cost = (
        estimate_cost_usd(model, inputs, outputs)
        if operation == "chat" or provider_of(model) == "local"
        else None
    )
    fields = {
        key: value
        for key, value in (meta or {}).items()
        if key in {"agent", "move", "profile", "session_id", "track_id", "user_id", "model_index"}
        and isinstance(value, int | str)
    }
    document = {
        **fields,
        "request_id": request_id,
        "operation": operation,
        "model": model,
        "latency_ms": latency_ms,
        "prompt_tokens": inputs,
        "completion_tokens": outputs,
        "total_tokens": total,
        "status": "ok",
        "estimated_cost_usd": cost,
        "counts_toward_budget": count_budget and bool(fields.get("user_id")),
        "created_at": datetime.now(UTC),
    }
    try:
        with bind_usage_db(mongo_db) as db:
            try:
                async with asyncio.timeout(2):
                    await db.llm_call_logs.insert_one(document)
            except Exception as exc:
                log.warning("llm_usage_log_failed", operation=operation, error=type(exc).__name__)
            if document["counts_toward_budget"]:
                async with asyncio.timeout(2):
                    await record_usage(
                        db,
                        user_id=fields["user_id"],
                        tokens_in=inputs or 0,
                        tokens_out=outputs or 0,
                        cost_usd=cost,
                    )
    except Exception as exc:
        log.warning("llm_metering_failed", operation=operation, error=type(exc).__name__)


async def _chat_once(
    client: httpx.AsyncClient,
    *,
    timeout_s: float,
    model: str,
    messages: list[dict],
    mongo_db: AsyncIOMotorDatabase | None,
    request_id: str | None,
    temperature: float | None,
    response_format: dict | None,
    meta: dict | None,
    max_attempts: int,
    max_tokens: int | None = None,
    api_key: str | None = None,
    api_base: str | None = None,
    count_budget: bool = True,
) -> str:
    settings = get_settings()
    payload: dict = {"model": model, "messages": messages}
    # Per-request credentials from the resolved entry. The proxy Authorization header
    # still carries LITELLM_MASTER_KEY.
    if api_key:
        payload["api_key"] = api_key
    if api_base:
        payload["api_base"] = api_base
    if temperature is not None:
        payload["temperature"] = temperature
    if response_format is not None:
        payload["response_format"] = response_format
    payload.update(generation_params(model, max_tokens))

    started = time.monotonic()
    last_error: LLMGatewayError | None = None
    data: dict | None = None
    attempts = max(1, min(max_attempts, 2))

    for attempt in range(attempts):
        try:
            resp = await client.post(
                f"{settings.litellm_url}/v1/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {settings.litellm_master_key}"},
                timeout=timeout_s,
            )
        except httpx.TimeoutException:
            cause = LLMCause.timeout
            last_error = LLMGatewayError(
                f"timeout: {model}",
                cause=cause,
                model=model,
            )
            log.warning(
                "llm_gateway_http_error",
                model=model,
                cause=cause.value,
                status_code=None,
                provider_code=None,
                retry_after_seconds=None,
                attempt=attempt + 1,
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )
            break
        except httpx.HTTPError as exc:
            cause = classify_http_failure(None, exc=exc)
            last_error = LLMGatewayError(
                f"network: {type(exc).__name__}",
                cause=cause,
                model=model,
            )
            log.warning(
                "llm_gateway_http_error",
                model=model,
                cause=cause.value,
                status_code=None,
                provider_code=None,
                retry_after_seconds=None,
                attempt=attempt + 1,
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )
            break

        body: object = None
        try:
            body = resp.json()
        except Exception:
            body = None
        provider_code = _provider_code_from_body(body, secret=api_key)
        retry_after = _parse_retry_after(resp)

        if resp.status_code == 429:
            cause = classify_http_failure(429, provider_code=provider_code)
            provider_wait = (
                float(retry_after) if retry_after is not None and retry_after > 0 else 30.0
            )
            # Same-model retry only: short jittered pause (never ignore Retry-After
            # when surfacing the error / setting cooldown on the chain).
            sleep_s = min(provider_wait, 2.5)
            sleep_s = max(0.4, sleep_s * (0.6 + 0.4 * (attempt + 1) / attempts))
            log.warning(
                "llm_gateway_http_error",
                model=model,
                cause=cause.value,
                status_code=429,
                provider_code=provider_code,
                retry_after_seconds=provider_wait,
                sleep_seconds=round(sleep_s, 2),
                attempt=attempt + 1,
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )
            if attempt < attempts - 1:
                await asyncio.sleep(sleep_s)
                continue
            raise LLMGatewayError(
                f"rate limited: {model}",
                cause=cause,
                status_code=429,
                retry_after_seconds=provider_wait,
                model=model,
                provider_code=provider_code,
            )

        if resp.status_code >= 400:
            cause = classify_http_failure(resp.status_code, provider_code=provider_code)
            log.warning(
                "llm_gateway_http_error",
                model=model,
                cause=cause.value,
                status_code=resp.status_code,
                provider_code=provider_code,
                retry_after_seconds=retry_after,
                attempt=attempt + 1,
                elapsed_ms=int((time.monotonic() - started) * 1000),
            )
            raise LLMGatewayError(
                f"HTTP {resp.status_code}: {model}",
                cause=cause,
                status_code=resp.status_code,
                retry_after_seconds=retry_after,
                model=model,
                provider_code=provider_code,
            )

        if not isinstance(body, dict):
            last_error = LLMGatewayError(
                f"invalid response: {model}",
                cause=LLMCause.unknown,
                status_code=resp.status_code,
                model=model,
            )
            break
        data = body
        break

    if data is None:
        err = last_error or LLMGatewayError(
            "LLM gateway call failed", cause=LLMCause.unknown, model=model
        )
        log.error(
            "llm_gateway_failed",
            model=model,
            cause=err.cause.value,
            status_code=err.status_code,
            provider_code=err.provider_code,
        )
        from app.core.metrics import LLM_CALLS

        LLM_CALLS.labels(alias=provider_of(model) or model, outcome="error").inc()
        raise err

    latency_ms = int((time.monotonic() - started) * 1000)
    log.info("llm_call_timing", model=model, latency_ms=latency_ms)
    await _meter_response(
        model=model,
        operation="chat",
        usage=data.get("usage") if isinstance(data, dict) else None,
        latency_ms=latency_ms,
        count_budget=count_budget,
        meta=meta,
        mongo_db=mongo_db,
        request_id=request_id,
    )

    try:
        message = data["choices"][0]["message"]
        content = message.get("content") if isinstance(message, dict) else None
        # gpt-oss / reasoning models may put the answer in `reasoning` with empty content.
        if not (isinstance(content, str) and content.strip()) and isinstance(message, dict):
            for key in ("reasoning", "reasoning_content"):
                alt = message.get(key)
                if isinstance(alt, str) and alt.strip():
                    content = alt
                    break
        if not isinstance(content, str):
            raise KeyError("content")
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMGatewayError(
            f"malformed completion: {model}",
            cause=LLMCause.unknown,
            model=model,
        ) from exc
    from app.core.metrics import LLM_CALLS

    LLM_CALLS.labels(alias=provider_of(model) or model, outcome="ok").inc()
    return content


async def chat_completion(
    client: httpx.AsyncClient | None = None,
    *,
    model: str,
    messages: list[dict],
    mongo_db: AsyncIOMotorDatabase | None = None,
    request_id: str | None = None,
    temperature: float | None = None,
    response_format: ResponseFormat = None,
    meta: dict | None = None,
    max_attempts: int = 2,
    max_tokens: int | None = None,
    timeout_s: float | None = None,
    user_id: Owner | None = None,
    purpose: Purpose = "default",
    start_index: int = 0,
    entries: list[ResolvedEntry] | None = None,
) -> str:
    """Gateway span around the completion. Attributes: alias, profile, latency, outcome."""
    from app.core.tracing import span

    started = time.monotonic()
    profile = str((meta or {}).get("profile") or "")
    outcome = "ok"
    with span(f"llm:{model}", alias=model, profile=profile) as current:
        try:
            return await _chat_completion_body(
                client,
                model=model,
                messages=messages,
                mongo_db=mongo_db,
                request_id=request_id,
                temperature=temperature,
                response_format=response_format,
                meta=meta,
                max_attempts=max_attempts,
                max_tokens=max_tokens,
                timeout_s=timeout_s,
                user_id=user_id,
                purpose=purpose,
                start_index=start_index,
                entries=entries,
            )
        except Exception:
            outcome = "error"
            raise
        finally:
            if current is not None:
                current.set_attribute("alias", model)
                current.set_attribute("profile", profile)
                current.set_attribute("outcome", outcome)
                current.set_attribute("latency", int((time.monotonic() - started) * 1000))


async def embeddings_available(user_id: Owner | None) -> bool:
    """True when an embedding model with a usable key can serve this caller.

    Mock mode always can. Otherwise the admin-chosen embedding model needs the
    owner's key, or the admin key when the owner may use it (``user_id=None`` is the
    system / admin route), so callers skip embedding instead of sending requests that
    are certain to be rejected.
    """
    from app.gateway.mock import mock_mode_enabled

    owner = require_owner(user_id)
    if mock_mode_enabled("embedding"):
        return True
    return await resolve_embedding(owner) is not None


async def embedding_completion(
    texts: list[str],
    *,
    user_id: Owner | None,
) -> list[list[float]]:
    """Embed with the admin-chosen embedding model. Mock mode never leaves the process."""
    owner = require_owner(user_id)
    if not texts:
        return []
    settings = get_settings()
    from app.gateway.mock import mock_embedding, mock_mode_enabled

    if mock_mode_enabled("embedding"):
        dim = settings.embedding_dim
        return [await mock_embedding(text, dim) for text in texts]
    entry = await resolve_embedding(owner)
    if entry is None:
        raise LlmNotConfigured(admin_side=owner is SYSTEM)
    payload: dict = {"model": entry.litellm_model, "input": texts}
    if key := request_api_key(entry):
        payload["api_key"] = key
    if entry.api_base:
        payload["api_base"] = entry.api_base
    client = await get_http_client()
    started = time.monotonic()
    resp = await client.post(
        f"{settings.litellm_url.rstrip('/')}/v1/embeddings",
        json=payload,
        headers={"Authorization": f"Bearer {settings.litellm_master_key}"},
        timeout=10.0,
    )
    resp.raise_for_status()
    data = resp.json()
    await _meter_response(
        model=entry.litellm_model,
        operation="embedding",
        usage=data.get("usage") if isinstance(data, dict) else None,
        latency_ms=int((time.monotonic() - started) * 1000),
        count_budget=entry.source == "admin",
        meta={"user_id": str(owner)} if owner is not SYSTEM else None,
    )
    rows = data.get("data") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        raise LLMGatewayError(
            "malformed embeddings", cause=LLMCause.unknown, model=entry.litellm_model
        )
    ordered = sorted(rows, key=lambda row: row.get("index", 0))
    return [list(row["embedding"]) for row in ordered]


async def chat_completion_stream(*, model: str, messages: list, meta: dict | None = None):
    """Yield text slices. Mock mode chunks the scripted reply. # future: LiteLLM stream=True."""
    del meta
    from app.gateway.mock import mock_mode_enabled

    text = ""
    if messages:
        last = messages[-1]
        text = str(last.get("content") if isinstance(last, dict) else last)
    if not mock_mode_enabled(model):
        yield text
        return
    step = 6
    for index in range(0, len(text), step):
        yield text[index : index + step]
