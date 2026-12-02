"""Map exceptions onto the stable cause vocabulary used by retry policies."""

import httpx
from pydantic import ValidationError
from sqlalchemy.exc import OperationalError

from app.gateway.llm import LLMGatewayError
from app.llm_access import LlmNotConfigured

_GATEWAY = {
    "rate_limited": "rate_limit",
    "timeout": "timeout",
    "schema_rejected": "schema",
    "auth_failed": "auth",
    "network": "connection",
    "overloaded": "upstream_5xx",
    "model_not_found": "bad_request",
}


def classify(exc: BaseException) -> str:
    """Stable cause name used by retry policies."""
    if isinstance(exc, LlmNotConfigured):
        return "not_configured"
    if isinstance(exc, LLMGatewayError):
        cause = getattr(exc.cause, "value", str(exc.cause))
        return _GATEWAY.get(cause, "unknown")
    if isinstance(exc, httpx.TimeoutException):
        return "timeout"
    if isinstance(exc, httpx.ConnectError | httpx.NetworkError):
        return "connection"
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status == 429:
            return "rate_limit"
        if status in (401, 403):
            return "auth"
        if status == 422:
            return "validation"
        if 400 <= status < 500:
            return "bad_request"
        if status >= 500:
            return "upstream_5xx"
        return "unknown"
    if isinstance(exc, ValidationError):
        return "schema"
    if isinstance(exc, OperationalError):
        return "connection"
    if isinstance(exc, OSError):
        return "connection"
    return "unknown"
