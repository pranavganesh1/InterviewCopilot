"""Mobile bearer tokens. Cookie refresh stays a separate path."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import jwt
from pydantic import BaseModel
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.auth_token import RefreshToken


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
