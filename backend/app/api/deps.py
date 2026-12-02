import uuid
from typing import NamedTuple

import jwt
from fastapi import Depends, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import IC_ACCESS_COOKIE, decode_token
from app.db.sqlalchemy import get_db
from app.flags import Flag, is_enabled
from app.models.user import User
from app.security.csrf import CSRF_ERROR_CODE, requires_csrf, verified_csrf
from app.security.tokens import decode_access_claims


class _Resolved(NamedTuple):
    user: User
    versioned: bool


def _bearer_token(request: Request) -> str | None:
    """Explicit bearer credentials (never sent automatically by a browser)."""
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    return header[7:].strip() or None


async def _resolve_token(token: str, db: AsyncSession) -> _Resolved | None:
    """Verify an access token; ``versioned`` marks tokens from the T7 lifecycle.

    A token whose ``ver`` claim differs from ``users.token_version`` is
    rejected, as is a legacy (unversioned) token once the version has moved
    above 0 — i.e. after any logout/reuse revocation.
    """
    try:
        claims = decode_access_claims(token)
        # Legacy tokens predate versioning and are implicitly at version 0.
        user_id = claims.sub if claims is not None else decode_token(token, "access")
        uid = uuid.UUID(user_id)
    except (jwt.PyJWTError, ValueError):
        return None
    user = await db.get(User, uid)
    if user is None:
        return None
    version = claims.ver if claims is not None else 0
    if version != user.token_version:
        return None
    return _Resolved(user, claims is not None)


async def _resolve_request(
    request: Request, db: AsyncSession, bearer: str | None
) -> _Resolved | None:
    if bearer is not None:
        return await _resolve_token(bearer, db)
    cookie = request.cookies.get(IC_ACCESS_COOKIE)
    if not cookie:
        return None
    return await _resolve_token(cookie, db)


def _access_token(request: Request) -> str | None:
    """Bearer wins when the flag is on. Otherwise only the cookie is read."""
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer ") and is_enabled(Flag.BEARER_AUTH):
        bearer = header.split(" ", 1)[1].strip()
        if bearer:
            return bearer
    return request.cookies.get(IC_ACCESS_COOKIE)


def _accepted_bearer(request: Request) -> str | None:
    """Bearer is ignored unless the bearer-auth flag is on."""
    token = _bearer_token(request)
    if token and is_enabled(Flag.BEARER_AUTH):
        return token
    return None


async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    """Require valid current credentials (401 otherwise).

    Cookie-authenticated mutations must echo the readable CSRF cookie. Bearer
    clients are exempt: the browser never sends an Authorization header
    cross-site, so there is no ambient credential to forge. CSRF is required
    for EVERY cookie-authenticated mutation regardless of token version —
    legacy (unversioned) tokens are not exempt. Only a non-empty bearer token
    (``bearer`` resolves to a real credential) skips the check.
    """
    bearer = _accepted_bearer(request)
    resolved = await _resolve_request(request, db, bearer)
    if resolved is None:
        detail = (
            "Invalid or expired token"
            if bearer or request.cookies.get(IC_ACCESS_COOKIE)
            else "Not authenticated"
        )
        raise HTTPException(status_code=401, detail=detail)
    cookie_csrf_required = (
        bearer is None
        and resolved.versioned
        and requires_csrf(request)
        and not verified_csrf(request)
    )
    if cookie_csrf_required:
        raise AppError(
            code=CSRF_ERROR_CODE,
            message="CSRF token missing or invalid",
            status_code=403,
        )
    return resolved.user


async def get_optional_user(request: Request, db: AsyncSession = Depends(get_db)) -> User | None:
    """Resolve credentials without raising — used by idempotent logout.

    Logout clears its own cookies and bumps the token version, so a forged
    request cannot escalate privileges; it is deliberately outside the CSRF
    gate. Every other authenticated endpoint goes through ``get_current_user``.
    """
    resolved = await _resolve_request(request, db, _accepted_bearer(request))
    return resolved.user if resolved is not None else None


async def get_optional_user(request: Request, db: AsyncSession = Depends(get_db)) -> User | None:
    """Resolve credentials without raising — used by idempotent logout.

    Logout clears its own cookies and bumps the token version, so a forged
    request cannot escalate privileges; it is deliberately outside the CSRF
    gate. Every other authenticated endpoint goes through ``get_current_user``.
    """
    resolved = await _resolve_request(request, db)
    return resolved.user if resolved is not None else None


async def require_admin(user: User = Depends(get_current_user)) -> User:
    """403 unless the signed-in email is in ADMIN_EMAILS (M11 admin portal)."""
    allowed = get_settings().admin_email_set
    if user.email.lower() not in allowed:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


async def get_request_mongo(request: Request) -> AsyncIOMotorDatabase:
    """Reuse the lifespan Mongo DB handle — never open a new Motor client per request."""
    mongo_db = getattr(request.app.state, "mongo_db", None)
    if mongo_db is None:
        raise HTTPException(status_code=503, detail="MongoDB unavailable")
    return mongo_db
