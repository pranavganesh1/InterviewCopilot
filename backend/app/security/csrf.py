"""Double-submit CSRF protection for cookie-authenticated API mutations.

``GET /api/v1/auth/csrf`` issues a random, readable ``ic_csrf`` cookie. Every
unsafe method (POST/PUT/PATCH/DELETE) authenticated by the access cookie must
echo that value in ``X-CSRF-Token``; the comparison is constant-time. Clients
that authenticate with ``Authorization: Bearer`` are exempt — they never rely
on ambient browser credentials, so there is no cross-site request to forge.

The verification helper is deliberately framework-agnostic: it is called from
``app.api.deps`` (the single cookie-auth entry point), so it covers every
authenticated mutation without a second global middleware layer.
"""

from __future__ import annotations

import hmac
import secrets

from fastapi import Request
from starlette.responses import Response

from app.core.config import get_settings

CSRF_COOKIE = "ic_csrf"
CSRF_HEADER = "X-CSRF-Token"
CSRF_ERROR_CODE = "csrf_failed"

MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

# A session lives at most a refresh token's worth of time; bound the readable
# cookie to a shorter window so a stale token cannot be replayed indefinitely.
CSRF_TTL_SECONDS = 12 * 3600


def new_csrf_token() -> str:
    """A fresh, URL-safe CSRF secret (256 bits of entropy)."""
    return secrets.token_urlsafe(32)


def set_csrf_cookie(response: Response, token: str) -> None:
    """Attach the readable double-submit cookie using the app's cookie policy."""
    response.set_cookie(
        CSRF_COOKIE,
        token,
        max_age=CSRF_TTL_SECONDS,
        httponly=False,
        samesite="lax",
        secure=get_settings().app_env.strip().lower() != "local",
        path="/",
    )


def tokens_match(cookie: str | None, header: str | None) -> bool:
    """Constant-time comparison; missing values never match."""
    if not cookie or not header:
        return False
    return hmac.compare_digest(cookie, header)


def is_bearer_request(request: Request) -> bool:
    """True when the caller explicitly authenticates with a non-empty bearer token.

    A bare ``Bearer `` scheme with no token is NOT bearer auth: the caller then
    falls back to ambient cookie credentials, so CSRF protection must not be
    skipped for it.
    """
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return False
    return bool(header[7:].strip())


def requires_csrf(request: Request) -> bool:
    """Unsafe, cookie-authenticated request that is not bearer-authenticated."""
    return request.method.upper() in MUTATING_METHODS and not is_bearer_request(request)


def verified_csrf(request: Request) -> bool:
    """Check the double-submit pair on a request that requires protection."""
    return tokens_match(request.cookies.get(CSRF_COOKIE), request.headers.get(CSRF_HEADER))
