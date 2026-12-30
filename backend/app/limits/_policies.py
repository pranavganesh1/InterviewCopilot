"""Policy registry and JSON-configurable overrides.

Defaults match the hardening brief. Operators can raise or lower any limit
with ``RATE_LIMIT_OVERRIDES`` (see README.md); identity-specific values win
over global policy values so a single noisy user or IP can be tuned without
changing the default for everyone.
"""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import structlog
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.config import get_settings
from app.limits._backend import incr_window, window_key
from app.limits.contracts import LimitScope, PolicyName, RateLimitPolicy

log = structlog.get_logger("limits")

POLICIES: dict[PolicyName, RateLimitPolicy] = {
    PolicyName.ONBOARDING_CHAT: RateLimitPolicy(
        name=PolicyName.ONBOARDING_CHAT,
        limit=20,
        window_seconds=60,
        scope=LimitScope.USER,
        message="You're sending messages a bit too quickly. Please wait a moment.",
    ),
    PolicyName.TRACK_CREATE: RateLimitPolicy(
        name=PolicyName.TRACK_CREATE,
        limit=10,
        window_seconds=3600,
        scope=LimitScope.USER,
        message="Too many interview plans created. Please try again later.",
    ),
    PolicyName.READINESS: RateLimitPolicy(
        name=PolicyName.READINESS,
        limit=5,
        window_seconds=3600,
        scope=LimitScope.USER,
        message="Please wait a moment before running another readiness check.",
    ),
    PolicyName.TURN_SUBMIT: RateLimitPolicy(
        name=PolicyName.TURN_SUBMIT,
        limit=60,
        window_seconds=3600,
        scope=LimitScope.USER,
        message="You're submitting answers too quickly. Please wait a moment.",
    ),
    PolicyName.AUTH_REFRESH: RateLimitPolicy(
        name=PolicyName.AUTH_REFRESH,
        limit=30,
        window_seconds=60,
        scope=LimitScope.IP,
        message="Too many refresh attempts. Please wait a moment.",
    ),
    PolicyName.PRACTICE_EXPORT: RateLimitPolicy(
        name=PolicyName.PRACTICE_EXPORT,
        limit=10,
        window_seconds=3600,
        scope=LimitScope.USER,
        message="Too many practice exports. Please wait a moment before trying again.",
    ),
}


def _load_overrides() -> dict[str, Any]:
    raw = getattr(get_settings(), "rate_limit_overrides", "")
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
    except (TypeError, ValueError):
        # Bad operator config must not take the API down; ignore it safely.
        log.warning("rate_limit_overrides_invalid", module="limits")
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        return None
    return value


def _apply(policy: RateLimitPolicy, override: Any) -> RateLimitPolicy:
    if isinstance(override, int) and not isinstance(override, bool):
        override = {"limit": override}
    if not isinstance(override, dict):
        return policy
    limit = _positive_int(override.get("limit")) or policy.limit
    window = _positive_int(override.get("window_seconds")) or policy.window_seconds
    return replace(policy, limit=limit, window_seconds=window)


def _override_for(entry: Any, name: PolicyName) -> Any:
    """Accept either ``{"limit": N}`` or ``{"policy_name": {"limit": N}}``."""
    if isinstance(entry, dict) and name.value in entry:
        return entry[name.value]
    return entry


def get_policy(
    name: PolicyName | str,
    *,
    user_id: str | None = None,
    ip: str | None = None,
) -> RateLimitPolicy:
    """Resolve the effective policy: identity override > IP > global > default."""
    policy = POLICIES[PolicyName(name)]
    config = _load_overrides()
    policy = _apply(policy, (config.get("policies") or {}).get(policy.name.value))
    if ip:
        policy = _apply(policy, _override_for((config.get("ips") or {}).get(ip), policy.name))
    if user_id:
        policy = _apply(
            policy, _override_for((config.get("users") or {}).get(user_id), policy.name)
        )
    return policy


async def check_chat_rate_limit(
    mongo_db: AsyncIOMotorDatabase,
    user_id: str,
    *,
    limit: int = 20,
    window_seconds: int = 60,
) -> float | None:
    """Migrated onboarding limiter: retry seconds when blocked, else None.

    The signature is unchanged from ``conversation_store.check_chat_rate_limit``
    so callers migrate without a behavior change; the implementation is now the
    atomic Mongo backend rather than an array push on a conversation document.
    """
    policy = POLICIES[PolicyName.ONBOARDING_CHAT]
    decision = await incr_window(
        mongo_db,
        window_key(policy.name, policy.scope, user_id),
        limit=limit if limit > 0 else policy.limit,
        window_seconds=window_seconds if window_seconds > 0 else policy.window_seconds,
    )
    return None if decision.allowed else float(decision.retry_after)
