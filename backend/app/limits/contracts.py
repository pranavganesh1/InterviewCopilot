"""Public value types for the rate-limit module.

Nothing in this module touches Mongo or FastAPI; it only describes the
policies and the outcome of one atomic window increment.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class PolicyName(StrEnum):
    """Names of the expensive operations protected by a rate limit."""

    ONBOARDING_CHAT = "onboarding_chat"
    TRACK_CREATE = "track_create"
    READINESS = "readiness"
    TURN_SUBMIT = "turn_submit"
    AUTH_REFRESH = "auth_refresh"
    PRACTICE_EXPORT = "practice_export"


class LimitScope(StrEnum):
    """Which identity owns the counter."""

    USER = "user"
    IP = "ip"


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    """Effective limits after defaults and configured overrides are merged."""

    name: PolicyName
    limit: int
    window_seconds: int
    scope: LimitScope
    message: str


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    """Result of one atomic increment of a fixed-window counter."""

    allowed: bool
    limit: int
    count: int
    remaining: int
    retry_after: int
    reset_after: int
