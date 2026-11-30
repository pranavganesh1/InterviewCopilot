"""Shared contracts for versioned cookie tokens.

Only opaque token strings cross the HTTP boundary; ``jti``/``fam`` values are
identifiers, never secrets, and are still excluded from logs by convention.

Task 8 (CSRF) consumes these names instead of re-deriving claim/error strings.
"""

from dataclasses import dataclass

ACCESS = "access"
REFRESH = "refresh"

REFRESH_REUSE_DETECTED = "refresh_reuse_detected"
REFRESH_INVALID = "refresh_invalid"


@dataclass(frozen=True, slots=True)
class TokenClaims:
    """Verified, typed claims carried by every versioned token."""

    sub: str
    type: str
    ver: int
    jti: str
    fam: str
    iat: int
    exp: int


class TokenLifecycleError(Exception):
    """Base class for token lifecycle failures; never carries token text."""


class InvalidRefreshToken(TokenLifecycleError):
    """Refresh token is malformed, expired, unknown, or no longer current."""


class RefreshTokenReuse(TokenLifecycleError):
    """A revoked refresh ``jti`` was replayed — treat the family as stolen."""
