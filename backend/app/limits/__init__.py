"""Public API for atomic, configurable rate limits.

Callers import only from ``app.limits`` — private ``_backend`` / ``_policies`` /
``_dependency`` modules are implementation details.
"""

from app.limits._backend import RATE_LIMIT_COLLECTION, incr_window, window_key
from app.limits._dependency import client_ip, enforce_rate_limit, rate_limit, rate_limit_error
from app.limits._policies import POLICIES, check_chat_rate_limit, get_policy
from app.limits.contracts import (
    LimitScope,
    PolicyName,
    RateLimitDecision,
    RateLimitPolicy,
)

__all__ = [
    "POLICIES",
    "RATE_LIMIT_COLLECTION",
    "LimitScope",
    "PolicyName",
    "RateLimitDecision",
    "RateLimitPolicy",
    "check_chat_rate_limit",
    "client_ip",
    "enforce_rate_limit",
    "get_policy",
    "incr_window",
    "rate_limit",
    "rate_limit_error",
    "window_key",
]
