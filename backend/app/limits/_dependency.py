"""FastAPI enforcement and client-IP resolution.

User-scoped limits depend on the signed-in user; IP-scoped limits (e.g. token
refresh) never trust ``X-Forwarded-For`` unless the direct peer is a configured
proxy. A rejected request raises ``AppError`` so Task 3's uniform envelope adds
``code`` / ``correlation_id`` and the ``Retry-After`` header.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from typing import Any, cast

import structlog
from fastapi import Depends, Request
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.errors import AppError
from app.limits._backend import incr_window, window_key
from app.limits._policies import get_policy
from app.limits.contracts import LimitScope, PolicyName
from app.models.user import User

log = structlog.get_logger("limits")
_UNSAFE_IP = "unknown"
Network = ipaddress.IPv4Network | ipaddress.IPv6Network
Proxy = str | Network


def rate_limit_error(message: str, retry_after: int) -> AppError:
    """Build the uniform 429 envelope with the legacy detail shape.

    ``AppError`` renders ``message`` as ``detail``; keeping a small safe dict
    here preserves the onboarding client's ``detail.cause`` /
    ``detail.retry_after_seconds`` contract while also giving every 429 the
    ``code`` / top-level ``retry_after`` / ``Retry-After`` header from Task 3.
    """
    return AppError(
        code="rate_limited",
        message=cast(
            Any,
            {
                "message": message,
                "cause": "rate_limited",
                "retry_after_seconds": retry_after,
            },
        ),
        status_code=429,
        retry_after=retry_after,
    )


def request_mongo(request: Request) -> AsyncIOMotorDatabase | None:
    """Reuse the lifespan handle; skip limiting if Mongo is not configured.

    Availability wins over throttling: an outage of the limit store must not
    take endpoints down. There is deliberately no in-memory fallback counter.
    """
    return getattr(request.app.state, "mongo_db", None)


def parse_trusted_proxies(raw: str | None) -> tuple[Proxy, ...]:
    """Parse a comma-separated list of proxy IPs / CIDRs; ignore bad entries."""
    result: list[Proxy] = []
    for part in (raw or "").split(","):
        value = part.strip()
        if not value:
            continue
        try:
            result.append(ipaddress.ip_network(value, strict=False))
        except ValueError:
            # A plain hostname is still a valid exact-match proxy entry.
            result.append(value)
    return tuple(result)


def _is_trusted(peer: str, trusted_proxies: Iterable[Proxy]) -> bool:
    for proxy in trusted_proxies:
        if isinstance(proxy, (ipaddress.IPv4Network, ipaddress.IPv6Network)):
            try:
                if ipaddress.ip_address(peer) in proxy:
                    return True
            except ValueError:
                continue
        elif peer == proxy:
            return True
    return False


def client_ip(
    request: Request,
    *,
    trusted_proxies: Iterable[Proxy] | None = None,
) -> str:
    """Resolve the caller IP without trusting spoofable forwarded headers.

    ``X-Forwarded-For`` is honoured only when the direct socket peer is a
    configured trusted proxy. The header is then walked right->left, skipping
    any hop that is itself a trusted proxy; the last untrusted hop (the
    address appended by the closest trusted proxy) wins. A client cannot
    spoof its IP by injecting a fake leftmost hop. When no trusted proxy is
    configured, the socket peer is always used.
    """
    proxies = parse_trusted_proxies(
        get_settings().rate_limit_trusted_proxies
        if trusted_proxies is None
        else ",".join(str(value) for value in trusted_proxies)
    )
    peer = request.client.host if request.client else ""
    peer = peer.strip() if peer else _UNSAFE_IP
    if not _is_trusted(peer, proxies):
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    # Walk right->left (nearest hop first); skip trusted proxies; take the
    # last untrusted hop. Fall back to the trusted peer if nothing qualifies.
    for part in reversed(forwarded.split(",")):
        candidate = part.strip()[:128]
        if not candidate:
            continue
        if not all(ch.isalnum() or ch in ".:-_" for ch in candidate):
            continue
        if _is_trusted(candidate, proxies):
            continue
        return candidate
    return peer


async def enforce_rate_limit(
    name: PolicyName | str,
    *,
    scope: LimitScope,
    mongo_db: AsyncIOMotorDatabase,
    user_id: str | None = None,
    ip: str | None = None,
) -> None:
    """Increment the effective policy counter and raise a 429 when exceeded."""
    policy = get_policy(name, user_id=user_id, ip=ip)
    identity = user_id if scope == LimitScope.USER else ip
    if not identity:
        # Fail closed on a missing identity rather than sharing one global bucket.
        identity = _UNSAFE_IP
    decision = await incr_window(
        mongo_db,
        window_key(policy.name, scope, identity),
        limit=policy.limit,
        window_seconds=policy.window_seconds,
    )
    if not decision.allowed:
        log.info(
            "rate_limit_rejected",
            module="limits",
            policy=policy.name.value,
            scope=scope.value,
            retry_after=decision.retry_after,
        )
        raise rate_limit_error(policy.message, decision.retry_after)


def rate_limit(
    name: PolicyName | str,
    *,
    scope: LimitScope = LimitScope.USER,
):
    """Build a FastAPI dependency that enforces ``name`` before endpoint code.

    Dependencies run before the endpoint body, so an ``AppError`` can never be
    swallowed by an endpoint's broad ``except Exception`` handler.
    """

    if scope == LimitScope.USER:

        async def user_dependency(
            request: Request,
            user: User = Depends(get_current_user),
        ) -> None:
            mongo_db = request_mongo(request)
            if mongo_db is None:
                log.warning("rate_limit_skipped", module="limits", reason="mongo_unavailable")
                return
            await enforce_rate_limit(
                name,
                scope=scope,
                mongo_db=mongo_db,
                user_id=str(user.id),
                ip=client_ip(request),
            )

        return user_dependency

    if scope == LimitScope.IP:

        async def ip_dependency(request: Request) -> None:
            mongo_db = request_mongo(request)
            if mongo_db is None:
                log.warning("rate_limit_skipped", module="limits", reason="mongo_unavailable")
                return
            await enforce_rate_limit(name, scope=scope, mongo_db=mongo_db, ip=client_ip(request))

        return ip_dependency

    raise ValueError(f"unsupported rate-limit scope: {scope}")
