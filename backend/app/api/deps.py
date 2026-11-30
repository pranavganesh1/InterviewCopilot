import uuid

import jwt
from fastapi import Depends, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorDatabase
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import IC_ACCESS_COOKIE, decode_token
from app.db.sqlalchemy import get_db
from app.models.user import User
from app.security.tokens import decode_access_claims


async def _user_from_access_cookie(request: Request, db: AsyncSession) -> User | None:
    """Shared verifier for the access cookie; returns None instead of raising.

    A token whose ``ver`` claim differs from ``users.token_version`` is
    rejected, as is a legacy (unversioned) token once the version has moved
    above 0 — i.e. after any logout/reuse revocation.
    """
    token = request.cookies.get(IC_ACCESS_COOKIE)
    if not token:
        return None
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
    return user


async def get_current_user(request: Request, db: AsyncSession = Depends(get_db)) -> User:
    """Require a valid, current access cookie (401 otherwise)."""
    if not request.cookies.get(IC_ACCESS_COOKIE):
        raise HTTPException(status_code=401, detail="Not authenticated")
    user = await _user_from_access_cookie(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return user


async def get_optional_user(request: Request, db: AsyncSession = Depends(get_db)) -> User | None:
    """Resolve the access cookie without raising — used by idempotent logout.

    CSRF middleware (Task 8) can depend on this without changing the auth
    surface: it sees the same verification rules as ``get_current_user``.
    """
    return await _user_from_access_cookie(request, db)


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
