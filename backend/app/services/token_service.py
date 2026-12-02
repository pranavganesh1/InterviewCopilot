"""Bearer token pairs and versioned cookie refresh.

Mobile clients use issue_pair and rotate. Browser cookies use issue_session
and rotate_refresh.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import jwt
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.auth_token import RefreshToken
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


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshReuseError(Exception):
    """A revoked refresh token was presented again."""


def _expires_in() -> int:
    return get_settings().access_token_ttl_minutes * 60


def _pair(user_id: uuid.UUID, jti: uuid.UUID, family_id: uuid.UUID) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(str(user_id)),
        refresh_token=create_refresh_token(str(user_id), jti=str(jti), family_id=str(family_id)),
        expires_in=_expires_in(),
    )


async def issue_pair(db: AsyncSession, user_id) -> TokenPair:
    now = datetime.now(UTC)
    settings = get_settings()
    jti = uuid.uuid4()
    family_id = uuid.uuid4()
    db.add(
        RefreshToken(
            jti=jti,
            user_id=user_id,
            family_id=family_id,
            issued_at=now,
            expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    await db.commit()
    return _pair(user_id, jti, family_id)


async def revoke_family(db: AsyncSession, family_id) -> None:
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    await db.commit()


async def rotate(db: AsyncSession, refresh_token: str) -> TokenPair:
    user_id = decode_token(refresh_token, "refresh")
    settings = get_settings()
    payload = jwt.decode(refresh_token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    jti_raw = payload.get("jti")
    family_raw = payload.get("fam")
    if not jti_raw or not family_raw:
        raise jwt.InvalidTokenError("refresh token has no family")
    row = await db.get(RefreshToken, uuid.UUID(str(jti_raw)))
    if row is None or str(row.user_id) != str(user_id):
        raise jwt.InvalidTokenError("unknown refresh token")
    now = datetime.now(UTC)
    expires = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=UTC)
    if expires <= now:
        raise jwt.InvalidTokenError("refresh token expired")
    if row.revoked_at is not None:
        await revoke_family(db, row.family_id)
        raise RefreshReuseError()
    new_jti = uuid.uuid4()
    row.revoked_at = now
    row.replaced_by = new_jti
    db.add(
        RefreshToken(
            jti=new_jti,
            user_id=row.user_id,
            family_id=row.family_id,
            issued_at=now,
            expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    await db.commit()
    return _pair(row.user_id, new_jti, row.family_id)


async def verify_google_id_token(id_token: str) -> dict:
    """Verify a Google ID token against Google's JWKS. Tests replace this."""
    from authlib.jose import JsonWebKey
    from authlib.jose import jwt as jose_jwt

    settings = get_settings()
    audiences = [
        item.strip()
        for item in (settings.google_client_id, *settings.google_mobile_client_ids.split(","))
        if item.strip()
    ]
    async with httpx.AsyncClient(timeout=5) as client:
        resp = await client.get("https://www.googleapis.com/oauth2/v3/certs")
        resp.raise_for_status()
        key_set = JsonWebKey.import_key_set(resp.json())
    claims = jose_jwt.decode(id_token, key_set)
    claims.validate()
    aud = claims.get("aud")
    allowed = aud in audiences or (isinstance(aud, list) and any(item in audiences for item in aud))
    issuer = claims.get("iss")
    if not allowed or issuer not in {"accounts.google.com", "https://accounts.google.com"}:
        raise ValueError("google_id_token")
    return {
        "sub": claims["sub"],
        "email": claims.get("email") or "",
        "name": claims.get("name") or "",
        "picture": claims.get("picture"),
    }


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
