"""Error envelopes: every failed request carries detail, code and correlation_id.

The string-detail shapes used by existing HTTPException callers must stay intact.
"""

import httpx

from app.core.errors import AppError
from app.main import create_app


def _client(app, *, raise_app_exceptions: bool = True) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions),
        base_url="http://test",
    )


async def test_error_envelope_has_code_and_correlation_id():
    app = create_app()

    @app.get("/_test/app-error")
    async def _raise_app_error():
        raise AppError(
            code="model_busy",
            message="The model is busy. Retry shortly.",
            status_code=503,
            retry_after=7,
            details={"component": "llm"},
        )

    async with _client(app) as client:
        resp = await client.get("/_test/app-error", headers={"X-Request-ID": "trace-abc-123"})

    assert resp.status_code == 503
    body = resp.json()
    assert body["detail"] == "The model is busy. Retry shortly."
    assert body["code"] == "model_busy"
    assert body["correlation_id"] == "trace-abc-123"
    assert body["retry_after"] == 7
    assert body["details"] == {"component": "llm"}
    assert resp.headers["X-Request-ID"] == "trace-abc-123"
    assert resp.headers["Retry-After"] == "7"


async def test_http_exception_keeps_string_detail_and_adds_envelope():
    app = create_app()

    @app.get("/_test/http-error")
    async def _raise_http_error():
        from fastapi import HTTPException

        raise HTTPException(status_code=409, detail="Session deadline passed")

    async with _client(app) as client:
        resp = await client.get("/_test/http-error", headers={"X-Request-ID": "trace-409"})

    assert resp.status_code == 409
    body = resp.json()
    assert body["detail"] == "Session deadline passed"
    assert body["code"]
    assert body["correlation_id"] == "trace-409"
    assert resp.headers["X-Request-ID"] == "trace-409"


async def test_unhandled_exception_does_not_leak_internals():
    app = create_app()

    @app.get("/_test/boom")
    async def _boom():
        raise RuntimeError("secret password=hunter2 internal stacktrace")

    # ServerErrorMiddleware re-raises after sending the response; ASGI transport
    # must not turn that into a client-side exception for this assertion.
    async with _client(app, raise_app_exceptions=False) as client:
        resp = await client.get("/_test/boom", headers={"X-Request-ID": "trace-500"})

    assert resp.status_code == 500
    body = resp.json()
    assert body["code"] == "internal_error"
    assert body["detail"] == "Internal server error"
    assert body["correlation_id"] == "trace-500"
    assert "hunter2" not in resp.text
    assert "stacktrace" not in resp.text.lower()
    assert resp.headers["X-Request-ID"] == "trace-500"
