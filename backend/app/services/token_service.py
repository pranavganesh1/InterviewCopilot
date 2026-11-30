"""DB-backed lifecycle for versioned cookie tokens.

Callers pass/return opaque token strings only. No token value, ``jti`` or
``fam`` is logged; security events carry ``module="security"`` and at most a
user id or a boolean outcome.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.refresh_token import RefreshTokenRow
from app.models.user import User
from app.security.contracts import InvalidRefreshToken, RefreshTokenReuse
from app.security.tokens import (
    decode_refresh_claims,
    mint_access_token,
    mint_refresh_token,
    new_family,
    new_jti,
)

log = get_logger(__name__)


def _log(event: str, **fields: object) -> None:
    log.info(event, module="security", **fields)


def _refresh_ttl_seconds() -> int:
    return get_settings().refresh_token_ttl_days * 24 * 3600


async def issue_session(db: AsyncSession, user: User) -> tuple[str, str]:
    """Mint an access/refresh pair in a new family and persist the refresh row."""
    family = new_family()
    refresh_jti = new_jti()
    ttl = _refresh_ttl_seconds()
    access = mint_access_token(str(user.id), user.token_version, family=family)
    refresh = mint_refresh_token(
        str(user.id), user.token_version, family, jti=refresh_jti, ttl_seconds=ttl
    )
    db.add(
        RefreshTokenRow(
            jti=refresh_jti,
            user_id=user.id,
            family=family,
            revoked=False,
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl),
        )
    )
    await db.commit()
    _log("session_issued", user_id=str(user.id))
    return access, refresh


def _user_id_from_sub(sub: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(sub)
    except ValueError:
        return None


async def rotate_refresh(db: AsyncSession, presented: str) -> tuple[User, str, str]:
    """Validate and rotate a refresh token.

    Returns ``(user, access, refresh)``. Raises ``InvalidRefreshToken`` for
    unusable tokens and ``RefreshTokenReuse`` (after revoking the family) when
    a revoked ``jti`` is replayed.
    """
    try:
        claims = decode_refresh_claims(presented)
    except jwt.PyJWTError as exc:
        raise InvalidRefreshToken from exc

    uid = _user_id_from_sub(claims.sub)
    user = await db.get(User, uid) if uid is not None else None
    if user is None:
        raise InvalidRefreshToken

    # Lock the row so two concurrent rotations of the same jti cannot both win.
    result = await db.execute(
        select(RefreshTokenRow).where(RefreshTokenRow.jti == claims.jti).with_for_update()
    )
    row = result.scalar_one_or_none()
    if (
        row is None
        or row.user_id != uid
        or row.family != claims.fam
        or row.expires_at < datetime.now(UTC)
    ):
        raise InvalidRefreshToken
    if row.revoked:
        # First detection revokes the family and bumps the version; later
        # replays still report reuse without bumping again.
        if claims.ver == user.token_version:
            await _revoke_family(db, user, row.family)
        raise RefreshTokenReuse
    if claims.ver != user.token_version:
        raise InvalidRefreshToken

    replacement_jti = new_jti()
    ttl = _refresh_ttl_seconds()
    access = mint_access_token(str(user.id), user.token_version, family=row.family)
    refresh = mint_refresh_token(
        str(user.id), user.token_version, row.family, jti=replacement_jti, ttl_seconds=ttl
    )
    row.revoked = True
    row.replaced_by = replacement_jti
    db.add(
        RefreshTokenRow(
            jti=replacement_jti,
            user_id=user.id,
            family=row.family,
            revoked=False,
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl),
        )
    )
    await db.commit()
    _log("refresh_rotated", user_id=str(user.id))
    return user, access, refresh


async def _revoke_family(db: AsyncSession, user: User, family: str) -> None:
    """Bump the user's version and revoke all refresh rows in one family."""
    user.token_version += 1
    await db.execute(
        update(RefreshTokenRow).where(RefreshTokenRow.family == family).values(revoked=True)
    )
    await db.commit()
    _log("refresh_family_revoked", user_id=str(user.id), reason="reuse_detected")


async def revoke_all(db: AsyncSession, user: User) -> None:
    """Bump the user's version and revoke every refresh row (logout)."""
    user.token_version += 1
    await db.execute(
        update(RefreshTokenRow).where(RefreshTokenRow.user_id == user.id).values(revoked=True)
    )
    await db.commit()
    _log("tokens_revoked", user_id=str(user.id), reason="logout")
