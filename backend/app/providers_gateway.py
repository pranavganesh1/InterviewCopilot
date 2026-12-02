"""Gateway-side BYOK resolution and provider-aware fallback scoping (P3).

Imports only the *public* ``app.providers`` API, and only lazily, so the gateway
keeps working while that module is being built out. When no stored credential
exists the resolution is a pure pass-through: no per-request ``api_key`` body
field is added and the existing Groq -> Gemini chain is untouched.

Security: plaintext keys are only ever returned in memory to the HTTP client.
Log records carry ``credential_source`` (user|global|env), provider id and
class-name-only error labels — never key material or provider response text.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from app.core.config import get_settings
from app.core.logging import get_logger

MODULE = "providers_gateway"
log = get_logger(MODULE)

CredentialSource = Literal["user", "global", "env"]

# LiteLLM aliases owned by infra/litellm/config.yaml. The BYOK aliases are
# provider-scoped deployments with NO LiteLLM-level fallback: a per-request key
# would be forwarded to a fallback deployment of another provider and 401.
_ALIAS_PROVIDERS: dict[str, str] = {
    "interview-chat": "groq",
    "structured-json": "groq",
    "interview-chat-gemini": "gemini",
    "structured-json-gemini": "gemini",
    "interview-chat-openrouter": "openrouter",
    "structured-json-openrouter": "openrouter",
    "interview-chat-openrouter-fallback": "openrouter",
    "structured-json-openrouter-fallback": "openrouter",
    "interview-chat-nim": "nim",
    "structured-json-nim": "nim",
}

# Order in which a saved key of another provider is borrowed when the call's own
# provider has none.
_BYOK_FALLBACK_ORDER: tuple[str, ...] = ("gemini", "openrouter", "nim", "groq")

_PREFIX_PROVIDERS: tuple[tuple[str, str], ...] = (
    ("openrouter/", "openrouter"),
    ("gemini/", "gemini"),
    ("groq/", "groq"),
    ("nim/", "nim"),
)

# Longest token first so "nvidia" does not shadow "nim".
_PROVIDER_TOKENS: tuple[tuple[str, str], ...] = (
    ("openrouter", "openrouter"),
    ("gemini", "gemini"),
    ("nvidia", "nim"),
    ("nim", "nim"),
    ("groq", "groq"),
)


@dataclass(frozen=True)
class CredentialOverride:
    """The active stored credential, decrypted in memory only."""

    provider: str
    api_key: str
    source: Literal["user", "global"]
    enabled: bool = True
    model_alias: str | None = None

    def __repr__(self) -> str:
        return (
            f"CredentialOverride(provider={self.provider!r}, api_key='***', "
            f"source={self.source!r}, enabled={self.enabled!r}, "
            f"model_alias={self.model_alias!r})"
        )


@dataclass(frozen=True)
class GatewayResolution:
    """Everything the gateway needs for one chat request."""

    model: str
    api_key: str | None
    credential_source: CredentialSource
    provider: str | None
    chain: tuple[str, ...]
    suppressed_fallbacks: tuple[str, ...] = ()

    def __repr__(self) -> str:
        return (
            f"GatewayResolution(model={self.model!r}, api_key='***', "
            f"credential_source={self.credential_source!r}, provider={self.provider!r}, "
            f"chain={self.chain!r}, suppressed_fallbacks={self.suppressed_fallbacks!r})"
        )


def _enum_value(value: object) -> str | None:
    if value is None:
        return None
    return str(getattr(value, "value", value))


def provider_for_model(model: str) -> str | None:
    """Map a LiteLLM alias (or raw provider/model name) to a provider id."""
    name = (model or "").strip()
    if name in _ALIAS_PROVIDERS:
        return _ALIAS_PROVIDERS[name]
    lowered = name.lower()
    for prefix, provider in _PREFIX_PROVIDERS:
        if lowered.startswith(prefix):
            return provider
    for token, provider in _PROVIDER_TOKENS:
        if token in lowered:
            return provider
    return None


def byok_alias_for(model: str, provider: str) -> str:
    """Provider-scoped alias with no cross-provider LiteLLM fallback."""
    use_case = "structured-json" if "structured-json" in model else "interview-chat"
    return f"{use_case}-{provider}-byok"


def scope_chain_to_provider(chain: Sequence[str], provider: str) -> tuple[list[str], list[str]]:
    """Split a candidate chain into same-provider and dropped alternatives."""
    kept: list[str] = []
    suppressed: list[str] = []
    for candidate in chain:
        (kept if provider_for_model(candidate) == provider else suppressed).append(candidate)
    return kept, suppressed


def _credentials_enabled() -> bool:
    return bool(get_settings().provider_credentials_enabled)


def _public_api():
    """Return the public app.providers module, or None while it is unavailable."""
    try:
        from app import providers  # noqa: PLC0415
    except ImportError:
        return None
    return providers


def _as_override(
    credential: object, provider: str, default_source: str
) -> CredentialOverride | None:
    """Duck-type an effective-credential result into our internal shape."""
    if credential is None:
        return None
    api_key = getattr(credential, "api_key", None) or getattr(credential, "decrypted_key", None)
    source = _enum_value(
        getattr(credential, "source", None)
        or getattr(credential, "credential_source", None)
        or default_source
    )
    if source not in ("user", "global"):
        source = default_source
    return CredentialOverride(
        provider=_enum_value(getattr(credential, "provider", None)) or provider,
        api_key=api_key or "",
        source=source,  # type: ignore[arg-type]
        enabled=bool(getattr(credential, "enabled", True)),
        model_alias=getattr(credential, "model_alias", None),
    )


async def _read_scope(
    api, db, provider_id: object, user_id: UUID | None, source: str
) -> CredentialOverride | None:
    """Read one (user|global) scope through the public async store API."""
    masked = await api.get_credential(db, user_id=user_id, provider=provider_id)
    if masked is None:
        return None
    model_alias = getattr(masked, "model_alias", None)
    if not getattr(masked, "enabled", True):
        # Keep a disabled marker so the resolver can log the fallthrough.
        return CredentialOverride(
            provider=str(getattr(provider_id, "value", provider_id)),
            api_key="",
            source=source,  # type: ignore[arg-type]
            enabled=False,
            model_alias=model_alias,
        )
    secret = await api.load_secret(db, user_id=user_id, provider=provider_id)
    if not secret:
        return None
    return CredentialOverride(
        provider=str(getattr(provider_id, "value", provider_id)),
        api_key=secret,
        source=source,  # type: ignore[arg-type]
        model_alias=model_alias,
    )


async def _read_public_api(api, db, provider: str, user_id: UUID | None):
    """Resolve user then global via the landed public store API."""
    provider_cls = getattr(api, "ProviderId", None)
    try:
        provider_id = provider_cls(provider) if provider_cls is not None else provider
    except ValueError:
        return None, None

    user_cred = None
    if user_id is not None:
        user_cred = await _read_scope(api, db, provider_id, user_id, "user")
    global_cred = await _read_scope(api, db, provider_id, None, "global")
    return user_cred, global_cred


async def _lookup_store(
    provider: str, user_id: UUID | None
) -> tuple[CredentialOverride | None, CredentialOverride | None]:
    """Read user and global credentials via the public app.providers API.

    The landed API is async and needs an AsyncSession. A single
    ``get_effective_credential`` export is accepted as a compatible fallback.
    """
    api = _public_api()
    if api is None:
        return None, None

    if callable(getattr(api, "get_credential", None)) and callable(
        getattr(api, "load_secret", None)
    ):
        from app.db.sqlalchemy import SessionFactory  # noqa: PLC0415

        async with SessionFactory() as db:
            return await _read_public_api(api, db, provider, user_id)

    effective = getattr(api, "get_effective_credential", None)
    if callable(effective):
        cred = _as_override(await effective(provider, user_id), provider, "global")
        if cred is not None:
            if cred.source == "user":
                return cred, None
            return None, cred
    return None, None


def _env_resolution(model: str, chain: Sequence[str], provider: str | None) -> GatewayResolution:
    log.info(
        "credential_resolved",
        module=MODULE,
        credential_source="env",
        provider=provider,
        model=model,
    )
    return GatewayResolution(
        model=model,
        api_key=None,
        credential_source="env",
        provider=provider,
        chain=tuple(chain),
    )


async def apply_credential(
    model: str,
    chain: Sequence[str],
    user_id: UUID | None = None,
) -> GatewayResolution:
    """Resolve stored credentials for ``model`` and scope fallbacks safely.

    Precedence: enabled user key -> enabled global key -> env (no override).
    A *disabled* credential is never selected and its secret is never read;
    a disabled user key does not shadow an enabled global key (it falls
    through to it), and a disabled global key falls through to env. Fallback
    suppression is scoped to the chosen provider in every case.
    A stored key routes to a provider-scoped BYOK alias; a ``model_alias``
    must itself be provider-scoped to the same provider or it is ignored;
    ``model == chain[0]``, the chain is non-empty, and cross-provider
    candidates are dropped so the per-request key is never sent to an
    un-scoped alias or another provider's deployment (including LiteLLM
    fallback deployments).
    """
    provider = provider_for_model(model)
    if provider is None or not _credentials_enabled():
        return _env_resolution(model, chain, provider)

    try:
        user_cred, global_cred = await _lookup_store(provider, user_id)
    except Exception as exc:  # noqa: BLE001 - degrade to env, log class name only
        log.warning("store_lookup_failed", module=MODULE, error_class=type(exc).__name__)
        return _env_resolution(model, chain, provider)

    # BYOK convenience: if the call's own provider has no stored credential but
    # another provider's credential is saved (global or user), use it. Gemini is
    # preferred over OpenRouter (free OpenRouter models are slow and time out on
    # structured output). This is what makes a saved key actually serve traffic
    # instead of sitting unused, while still requiring an explicit stored
    # credential.
    if user_cred is None and global_cred is None:
        for alt in _BYOK_FALLBACK_ORDER:
            if alt == provider:
                continue
            try:
                alt_user, alt_global = await _lookup_store(alt, user_id)
            except Exception as exc:  # noqa: BLE001 - degrade to env, log class name only
                log.warning("store_lookup_failed", module=MODULE, error_class=type(exc).__name__)
                continue
            if any(c is not None and c.enabled for c in (alt_user, alt_global)):
                user_cred, global_cred = alt_user, alt_global
                provider = alt
                log.info(
                    "provider_switched",
                    module=MODULE,
                    reason=f"{alt}_credential_available",
                    provider=provider,
                    credential_source=("user" if user_cred is not None else "global"),
                )
                break

    chosen: CredentialOverride | None = None
    source: Literal["user", "global"] = "global"
    if user_cred is not None:
        if user_cred.enabled:
            chosen, source = user_cred, "user"
        else:
            log.info(
                "provider_fallback",
                module=MODULE,
                reason="disabled_user_key",
                credential_source="global",
                provider=provider,
            )
    if chosen is None and global_cred is not None:
        if global_cred.enabled:
            chosen, source = global_cred, "global"
        else:
            log.info(
                "provider_fallback",
                module=MODULE,
                reason="disabled_global_key",
                credential_source="env",
                provider=provider,
            )

    if chosen is None or not chosen.api_key:
        return _env_resolution(model, chain, provider)

    primary = byok_alias_for(model, provider)
    if chosen.model_alias:
        alias = chosen.model_alias.strip()
        alias_provider = provider_for_model(alias) if alias else None
        # model_alias must be provider-scoped to the same provider; an
        # un-scoped or cross-provider alias must not receive the injected key.
        # Exception: OpenRouter credentials may specify a raw OpenRouter model
        # id (e.g. "nvidia/nemotron-...:free") which our token heuristic may
        # misclassify; accept vendor/model ids for the openrouter provider and
        # normalize to the openrouter/ prefix LiteLLM expects.
        if (
            provider == "openrouter"
            and alias_provider != "openrouter"
            and alias
            and "/" in alias
            and not alias.startswith(("groq/", "gemini/", "nim/"))
        ):
            alias = f"openrouter/{alias}"
            alias_provider = "openrouter"
        if not alias or alias_provider != provider:
            log.warning(
                "credential_alias_provider_mismatch",
                module=MODULE,
                provider=provider,
                alias_provider=alias_provider,
            )
        else:
            primary = alias

    # When we rewrite to a BYOK alias, the original primary (and its configured
    # cross-provider fallback) must not be retried with the injected key.
    candidate_pool = [primary]
    for candidate in chain:
        if candidate == primary or (primary != model and candidate == model):
            continue
        candidate_pool.append(candidate)
    kept, suppressed = scope_chain_to_provider(candidate_pool, provider)
    # Invariant: chain[0] == primary, chain non-empty, every candidate scoped
    # to `provider`. Scoping must never drop the injected-key target.
    if kept[:1] != [primary]:
        kept = [primary, *[k for k in kept if k != primary]]
    if suppressed:
        log.info(
            "provider_fallback_scoped",
            module=MODULE,
            credential_source=source,
            provider=provider,
            suppressed_count=len(suppressed),
        )
    log.info(
        "credential_resolved",
        module=MODULE,
        credential_source=source,
        provider=provider,
        model=model,
        effective_model=primary,
    )
    return GatewayResolution(
        model=primary,
        api_key=chosen.api_key,
        credential_source=source,
        provider=provider,
        chain=tuple(kept),
        suppressed_fallbacks=tuple(suppressed),
    )
