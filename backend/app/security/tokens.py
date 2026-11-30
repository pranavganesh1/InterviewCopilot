"""JWT issuance and verification for versioned access/refresh cookie pairs.

Every newly minted token carries:

* ``ver`` — mirrors ``users.token_version``; a mismatch invalidates the token.
* ``jti`` — unique token id; refresh jtis are tracked server-side for rotation.
* ``fam`` — refresh family id; rotation keeps the family, reuse kills it.

Legacy tokens minted by ``app.core.security`` before this lifecycle existed
have no ``ver``/``jti``/``fam``. They are accepted implicitly at version 0 so
existing integrations keep working; see ``app/security/README.md``.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt

from app.core.config import get_settings
from app.core.security import IC_ACCESS_COOKIE as IC_ACCESS_COOKIE
from app.core.security import IC_REFRESH_COOKIE as IC_REFRESH_COOKIE
from app.security.contracts import ACCESS, REFRESH, TokenClaims


def new_jti() -> str:
    """Opaque, unique token identifier."""
    return str(uuid.uuid4())


def new_family() -> str:
    """Opaque, unique refresh-family identifier."""
    return str(uuid.uuid4())


def _encode(
    token_type: str,
    subject: str,
    version: int,
    jti: str,
    family: str,
    ttl_seconds: int,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "type": token_type,
        "ver": int(version),
        "jti": jti,
        "fam": family,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=ttl_seconds)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def mint_access_token(
    user_id: str,
    version: int,
    *,
    family: str | None = None,
    jti: str | None = None,
    ttl_seconds: int | None = None,
) -> str:
    settings = get_settings()
    ttl = ttl_seconds if ttl_seconds is not None else settings.access_token_ttl_minutes * 60
    return _encode(ACCESS, str(user_id), version, jti or new_jti(), family or new_family(), ttl)


def mint_refresh_token(
    user_id: str,
    version: int,
    family: str,
    *,
    jti: str | None = None,
    ttl_seconds: int | None = None,
) -> str:
    settings = get_settings()
    ttl = ttl_seconds if ttl_seconds is not None else settings.refresh_token_ttl_days * 24 * 3600
    return _encode(REFRESH, str(user_id), version, jti or new_jti(), family, ttl)


def _decode_payload(token: str, expected_type: str) -> dict:
    settings = get_settings()
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"expected {expected_type} token")
    return payload


def _claims(payload: dict) -> TokenClaims:
    return TokenClaims(
        sub=str(payload["sub"]),
        type=str(payload["type"]),
        ver=int(payload["ver"]),
        jti=str(payload["jti"]),
        fam=str(payload["fam"]),
        iat=int(payload["iat"]),
        exp=int(payload["exp"]),
    )


def decode_access_claims(token: str) -> TokenClaims | None:
    """Return claims for a versioned access token, or ``None`` for a legacy one.

    Signature, expiry and token type are always verified. A token without a
    ``ver`` claim predates lifecycle tracking and is accepted at version 0.
    """
    payload = _decode_payload(token, ACCESS)
    if "ver" not in payload:
        return None
    return _claims(payload)


def decode_refresh_claims(token: str) -> TokenClaims:
    """Strictly decode a versioned refresh token; raise ``PyJWTError`` if invalid."""
    payload = _decode_payload(token, REFRESH)
    try:
        return _claims(payload)
    except (KeyError, TypeError, ValueError) as exc:
        raise jwt.InvalidTokenError("refresh token missing lifecycle claims") from exc
