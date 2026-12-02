import re
import time
import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import get_logger
from app.core.security_headers import get_security_headers

log = get_logger(__name__)

# Caller-supplied IDs are untrusted: only short, boring tokens are accepted.
# Anything else is replaced with a uuid4 so log lines cannot be poisoned with
# control characters, fake keys or oversized payloads.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9_.:-]{8,64}\Z")


def _resolve_request_id(raw: str | None) -> str:
    if raw and _SAFE_REQUEST_ID.fullmatch(raw):
        return raw
    return str(uuid.uuid4())


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Ensure every request carries a validated X-Request-ID bound to logs."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = _resolve_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = request_id
        structlog.contextvars.bind_contextvars(request_id=request_id)
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            log.info(
                "request_completed",
                module=__name__,
                method=request.method,
                path=request.url.path,
                status=status,
                duration_ms=duration_ms,
                request_id=request_id,
            )
            structlog.contextvars.unbind_contextvars("request_id")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Stamp the standard browser security headers on every API response.

    The policy is resolved once at startup from ``app_env``: HSTS is omitted
    for local plain-HTTP development but present in staging/prod.
    """

    def __init__(self, app, app_env: str | None = None) -> None:
        super().__init__(app)
        self._headers = get_security_headers(app_env)

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        response = await call_next(request)
        for name, value in self._headers.items():
            response.headers[name] = value
        return response


def _version_tuple(value: str) -> tuple[int, ...]:
    parts: list[int] = []
    for piece in (value or "").split("."):
        digits = ""
        for char in piece:
            if char.isdigit():
                digits += char
            else:
                break
        parts.append(int(digits or 0))
    return tuple(parts)


def client_version_too_old(header: str | None, minimum: str) -> bool:
    if not header or not header.strip():
        return False
    client = _version_tuple(header.strip())
    floor = _version_tuple(minimum)
    width = max(len(client), len(floor))
    client += (0,) * (width - len(client))
    floor += (0,) * (width - len(floor))
    return client < floor


class ClientVersionMiddleware(BaseHTTPMiddleware):
    """426 when a native client is older than min_client_version."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        from fastapi.responses import JSONResponse

        from app.core.config import get_settings

        minimum = get_settings().min_client_version
        if client_version_too_old(request.headers.get("x-client-version"), minimum):
            return JSONResponse({"detail": "client_update_required"}, status_code=426)
        return await call_next(request)
