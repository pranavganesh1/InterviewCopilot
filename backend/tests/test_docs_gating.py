"""Interactive API docs are a local-only convenience, not a production surface."""

from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest

from app.main import create_app

_DOC_PATHS = ("/docs", "/redoc", "/openapi.json")


def _fake_settings(app_env: str, *, enable_docs: bool = False):
    """Minimal Settings stand-in so create_app() can run under a chosen env."""
    return SimpleNamespace(
        app_name="TestApp",
        app_env=app_env,
        log_level="INFO",
        frontend_url="http://test",
        session_secret="s" * 32,
        enable_docs=enable_docs,
    )


def _app(monkeypatch, app_env: str, *, enable_docs: bool = False):
    monkeypatch.setattr(
        "app.main.get_settings",
        lambda: _fake_settings(app_env, enable_docs=enable_docs),
    )
    return create_app()


async def _status(test_app, path: str) -> int:
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return (await client.get(path)).status_code


@pytest.mark.parametrize("path", _DOC_PATHS)
async def test_docs_available_in_local(monkeypatch, path):
    assert await _status(_app(monkeypatch, "local"), path) == 200


@pytest.mark.parametrize("path", _DOC_PATHS)
async def test_docs_hidden_in_prod(monkeypatch, path):
    assert await _status(_app(monkeypatch, "prod"), path) == 404


@pytest.mark.parametrize("path", _DOC_PATHS)
async def test_docs_can_be_opted_in_outside_local(monkeypatch, path):
    """ENABLE_DOCS=true restores the docs surface in staging/prod on demand."""
    assert await _status(_app(monkeypatch, "staging", enable_docs=True), path) == 200
