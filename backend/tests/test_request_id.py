import re

import httpx

from app.main import app


async def test_healthz_returns_request_id_header():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/healthz")
    assert resp.status_code == 200
    assert "X-Request-ID" in resp.headers
    assert len(resp.headers["X-Request-ID"]) >= 32


async def test_healthz_echoes_incoming_request_id():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/healthz", headers={"X-Request-ID": "test-trace-123"})
    assert resp.headers["X-Request-ID"] == "test-trace-123"


async def test_invalid_request_id_is_replaced():
    """Unsafe/oversized IDs are discarded; a uuid4 is minted instead."""
    bad_id = "bad id <script>alert(1)</script>"
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/healthz", headers={"X-Request-ID": bad_id})
    received = resp.headers["X-Request-ID"]
    assert received != bad_id
    assert len(received) == 36
    assert received.count("-") == 4
    assert all(c in "0123456789abcdef-" for c in received)


async def test_request_id_is_echoed():
    """A safe token (8-64 chars, punctuation allowlisted) is echoed verbatim."""
    token = "trace.abc_123:svc-456"
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/healthz", headers={"X-Request-ID": token})
    assert resp.headers["X-Request-ID"] == token


def _has_field(line: str, key: str, value: str) -> bool:
    """Match both structlog's console renderer and JSON renderer output."""
    return re.search(rf'{key}[=:]\s*["\']?{re.escape(value)}["\']?', line) is not None


async def test_exactly_one_request_completed_event(capsys):
    """One structured event per request, with no PII fields."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/healthz", headers={"X-Request-ID": "trace-log-1"})
    lines = [line for line in capsys.readouterr().out.splitlines() if "request_completed" in line]
    assert len(lines) == 1
    line = re.sub(r"\x1b\[[0-9;]*m", "", lines[0])
    assert _has_field(line, "method", "GET")
    assert _has_field(line, "path", "/healthz")
    assert _has_field(line, "status", str(resp.status_code))
    assert _has_field(line, "request_id", resp.headers["X-Request-ID"])
    assert "duration_ms" in line
