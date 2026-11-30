import uuid

import structlog
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Ensure every request/response carries an X-Request-ID and it is bound to logs."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        structlog.contextvars.bind_contextvars(request_id=request_id)
        try:
            response = await call_next(request)
        finally:
            structlog.contextvars.unbind_contextvars("request_id")
        response.headers["X-Request-ID"] = request_id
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
