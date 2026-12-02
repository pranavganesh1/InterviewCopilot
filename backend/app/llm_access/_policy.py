"""Pure resolution policy: which model routes may a caller use, in what order.

No database, settings or HTTP imports: every input arrives as an argument.
"""

from app.providers import ProviderId, get_provider

from .contracts import (
    AccessDecision,
    AccessProfile,
    KeyMaterial,
    OrderEntry,
    Purpose,
    ResolvedEntry,
    Source,
)

_LOCAL = "local"


def decide_access(profile: AccessProfile, *, free_onboarding: bool) -> AccessDecision:
    """Derive the capability flags for a user from their stored profile."""
    blocked = profile.onboarding_access == "blocked"
    allowed = profile.onboarding_access == "allowed"
    return AccessDecision(
        is_admin=profile.is_admin,
        is_paid=profile.is_paid,
        onboarding_access=profile.onboarding_access,
        may_use_admin_keys=profile.is_admin or profile.is_paid,
        onboarding_uses_admin_keys=profile.is_admin
        or (not blocked and (free_onboarding or allowed)),
    )


# Preference when a default order is built from a user's keys: the order existing
# credentials were migrated in, then the local server last.
_DEFAULT_PREFERENCE = ("gemini", "openrouter", "nim", "groq", "local")


def _default_order(user_keys: dict[str, KeyMaterial]) -> list[OrderEntry]:
    """One entry per usable key of the user, using the provider's catalog default model."""
    entries: list[OrderEntry] = []
    for provider in _DEFAULT_PREFERENCE:
        if not _usable(provider, user_keys.get(provider)):
            continue
        alias = get_provider(provider).default_alias
        model = alias.split("/", 1)[1] if "/" in alias else alias
        entries.append(OrderEntry(provider=ProviderId(provider), model=model))
    return entries


def litellm_model(provider: str, model: str) -> str:
    """LiteLLM route for a provider/model pair (``local`` rides the ``openai/*`` route)."""
    return f"openai/{model}" if provider == _LOCAL else f"{provider}/{model}"


def _usable(provider: str, material: KeyMaterial | None) -> bool:
    if material is None:
        return False
    if provider == _LOCAL:
        return bool(material.base_url)
    return bool(material.api_key)


def _resolve(provider: str, model: str, material: KeyMaterial, source: Source) -> ResolvedEntry:
    return ResolvedEntry(
        provider=provider,
        litellm_model=litellm_model(provider, model),
        api_key=material.api_key or None,
        api_base=material.base_url if provider == _LOCAL else None,
        source=source,
    )


def _walk(
    order: list[OrderEntry],
    user_keys: dict[str, KeyMaterial],
    admin_keys: dict[str, KeyMaterial],
    *,
    use_admin_keys: bool,
) -> list[ResolvedEntry]:
    resolved: list[ResolvedEntry] = []
    seen: set[tuple[str, str]] = set()
    for entry in order:
        provider = entry.provider.value
        if not entry.enabled or (provider, entry.model) in seen:
            continue
        user_material = user_keys.get(provider)
        admin_material = admin_keys.get(provider)
        if _usable(provider, user_material):
            resolved.append(_resolve(provider, entry.model, user_material, "user"))  # type: ignore[arg-type]
        elif use_admin_keys and _usable(provider, admin_material):
            resolved.append(_resolve(provider, entry.model, admin_material, "admin"))  # type: ignore[arg-type]
        else:
            continue
        seen.add((provider, entry.model))
    return resolved


def select_entries(
    profile: AccessProfile,
    *,
    purpose: Purpose,
    user_order: list[OrderEntry],
    admin_order: list[OrderEntry],
    user_keys: dict[str, KeyMaterial],
    admin_keys: dict[str, KeyMaterial],
    free_onboarding: bool,
) -> list[ResolvedEntry]:
    """Ordered, usable routes for one caller and purpose (see spec section 1.1)."""
    if profile.user_id is None:  # system call: admin order, admin keys only
        return _walk(admin_order, {}, admin_keys, use_admin_keys=True)

    if not profile.is_admin:
        # ``local`` points the server at a URL of the user's choosing (SSRF): only an
        # admin's own credential may do that. A non-admin's stored local credential is
        # never used, whatever got into the database.
        user_keys = {name: key for name, key in user_keys.items() if name != _LOCAL}
    access = decide_access(profile, free_onboarding=free_onboarding)
    use_admin = access.may_use_admin_keys or (
        purpose == "onboarding" and access.onboarding_uses_admin_keys
    )
    # A user's own keys are always usable (spec 1.1). Without a personal order their
    # chain takes the admin order's shape: their key where they have one, the admin key
    # only where admin keys are allowed.
    order = user_order or admin_order
    resolved = _walk(order, user_keys, admin_keys, use_admin_keys=use_admin)
    if not resolved and not user_order:
        # A usable key of their own must never be a dead end because no order exists (or
        # the admin order names other providers): serve the user's key with the
        # catalog's default model for it.
        resolved = _walk(_default_order(user_keys), user_keys, {}, use_admin_keys=False)
    if not resolved and user_order and use_admin and purpose == "onboarding":
        # Own order has nothing usable: onboarding falls back to the admin default order.
        resolved = _walk(admin_order, user_keys, admin_keys, use_admin_keys=True)
    return resolved
