"""Browser security headers at the HTTP edge (API middleware + nginx SPA)."""

from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import httpx

from app.core.security_headers import (
    BASE_SECURITY_HEADERS,
    HSTS_HEADER,
    get_security_headers,
)
from app.main import app, create_app

_NGINX_CONF = Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf"


def _fake_settings(app_env: str, **overrides):
    """Minimal Settings stand-in so create_app() can run under a chosen env."""
    values = {
        "app_name": "TestApp",
        "app_env": app_env,
        "log_level": "INFO",
        "frontend_url": "http://test",
        "session_secret": "s" * 32,
        "enable_docs": False,
    }
    values.update(overrides)
    return SimpleNamespace(**values)


async def _get(test_app, path: str = "/healthz"):
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


async def test_api_security_headers_present():
    """Every API response carries the canonical browser security headers."""
    resp = await _get(app)
    assert resp.status_code == 200
    for name, value in BASE_SECURITY_HEADERS.items():
        assert resp.headers[name] == value, name

    csp = resp.headers["Content-Security-Policy"]
    # Monaco spawns workers from blob URLs and injects a little inline style.
    assert "worker-src 'self' blob:" in csp
    assert "style-src 'self' 'unsafe-inline'" in csp
    # Same-origin only: no external CDN/script origins.
    assert "http://" not in csp
    assert "https://" not in csp


async def test_api_hsts_only_outside_local(monkeypatch):
    """HSTS is added in staging/prod but omitted for plain-HTTP local dev."""
    assert "Strict-Transport-Security" not in get_security_headers("local")

    monkeypatch.setattr("app.main.get_settings", lambda: _fake_settings("prod"))
    resp = await _get(create_app())
    assert resp.status_code == 200
    for name, value in HSTS_HEADER.items():
        assert resp.headers[name] == value


def test_nginx_security_headers_present():
    """The SPA edge sets the same policy as the API, with `always` coverage."""
    conf = _NGINX_CONF.read_text(encoding="utf-8")
    # Deployed nginx is behind TLS, so its policy includes HSTS too.
    for name, value in get_security_headers("prod").items():
        pattern = rf'^\s*add_header\s+{re.escape(name)}\s+"{re.escape(value)}"\s+always;'
        assert re.search(pattern, conf, re.MULTILINE), f"nginx.conf missing header: {name}"
