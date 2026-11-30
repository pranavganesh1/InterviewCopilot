"""Uniform, traceable API error envelopes.

Every error response produced here contains ``detail``, ``code`` and
``correlation_id``. The ``correlation_id`` is the request ID minted/validated by
``RequestIdMiddleware`` and echoed in the ``X-Request-ID`` response header, so a
failed request can be traced end-to-end with a single value.

Existing string-dict ``detail`` shapes raised via ``HTTPException`` are kept
verbatim — only sibling fields are added. Exception messages, stack traces,
tokens and uploaded content are never copied into a response body.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import get_logger

log = get_logger(__name__)

GENERIC_DETAIL = "Internal server error"

_CODE_BY_STATUS = {
    400: "bad_request",
    401: "unauthorized",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "rate_limited",
    500: "internal_error",
    503: "service_unavailable",
}


class AppError(Exception):
    """An application error that is safe to expose to API clients.

    ``message`` must be written for end users: never interpolate secrets,
    connection strings, resumes, answers or raw exception text into it.
    """

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 500,
        retry_after: int | None = None,
        details: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        self.details = details or {}
        self.headers = headers or {}
        super().__init__(message)


def _correlation_id(request: Request) -> str:
    """Reuse the middleware request ID; fall back only when middleware is absent."""
    existing = getattr(request.state, "request_id", None)
    return existing if isinstance(existing, str) and existing else str(uuid.uuid4())


def _response(
    request: Request,
    *,
    detail: Any,
    code: str,
    status_code: int,
    headers: dict[str, str] | None = None,
    retry_after: int | None = None,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "detail": detail,
        "code": code,
        "correlation_id": _correlation_id(request),
    }
    if retry_after is not None:
        body["retry_after"] = retry_after
    if details:
        body["details"] = details

    response_headers = dict(headers or {})
    # Set here too: a generic 500 is produced by ServerErrorMiddleware outside
    # RequestIdMiddleware, so the middleware cannot echo its header in that case.
    response_headers["X-Request-ID"] = body["correlation_id"]
    if retry_after is not None:
        response_headers["Retry-After"] = str(retry_after)
    return JSONResponse(content=body, status_code=status_code, headers=response_headers)


def _log_failure(
    request: Request,
    code: str,
    status_code: int,
    *,
    error_class: str | None = None,
) -> None:
    """Log one safe failure line — method/path/status/code, never payloads."""
    fields: dict[str, Any] = {
        "module": __name__,
        "method": request.method,
        "path": request.url.path,
        "status": status_code,
        "code": code,
        "correlation_id": _correlation_id(request),
    }
    if error_class is not None:
        fields["error_class"] = error_class
    if status_code >= 500:
        log.warning("request_failed", **fields)
    else:
        log.info("request_failed", **fields)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    _log_failure(request, exc.code, exc.status_code)
    return _response(
        request,
        detail=exc.message,
        code=exc.code,
        status_code=exc.status_code,
        headers=exc.headers,
        retry_after=exc.retry_after,
        details=exc.details,
    )


def _retry_after_seconds(detail: Any) -> int | None:
    """Pull ``retry_after_seconds`` from a structured error detail, if present."""
    if not isinstance(detail, dict):
        return None
    value = detail.get("retry_after_seconds")
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        seconds = value
    elif isinstance(value, float):
        seconds = int(value)
    elif isinstance(value, str) and value.strip().isdigit():
        seconds = int(value.strip())
    else:
        return None
    return seconds if seconds >= 0 else None


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail
    nested_code = detail.get("code") if isinstance(detail, dict) else None
    code = (
        nested_code
        if isinstance(nested_code, str)
        else _CODE_BY_STATUS.get(exc.status_code, f"http_{exc.status_code}")
    )
    headers = dict(exc.headers or {})
    # Every 429 — whether raised as AppError or a raw HTTPException — shares
    # one shape {detail, code='rate_limited', retry_after} + Retry-After.
    # Raw 429s are routed through the same AppError envelope; Retry-After is
    # taken from detail.retry_after_seconds when present.
    if exc.status_code == 429:
        return await app_error_handler(
            request,
            AppError(
                code="rate_limited",
                message=detail,  # type: ignore[arg-type]
                status_code=429,
                retry_after=_retry_after_seconds(detail),
                headers=headers,
            ),
        )
    _log_failure(request, code, exc.status_code)
    return _response(
        request,
        detail=detail,
        code=code,
        status_code=exc.status_code,
        headers=headers,
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Drop ``input``/``ctx`` — submitted values may contain resumes or answers.
    safe_errors = [
        {key: jsonable_encoder(error.get(key)) for key in ("type", "loc", "msg") if key in error}
        for error in exc.errors()
    ]
    _log_failure(request, "validation_error", 422)
    return _response(request, detail=safe_errors, code="validation_error", status_code=422)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Class name only: never log or return the exception message/traceback.
    _log_failure(request, "internal_error", 500, error_class=exc.__class__.__name__)
    return _response(
        request,
        detail=GENERIC_DETAIL,
        code="internal_error",
        status_code=500,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Install the uniform error envelope handlers on an app."""
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    # Exception/500 handlers are installed on ServerErrorMiddleware by Starlette.
    app.add_exception_handler(Exception, unhandled_exception_handler)
