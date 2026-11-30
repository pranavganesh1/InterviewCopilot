"""Qdrant is a degradable readiness check and never fails /readyz alone."""

import httpx

from app.main import create_app


def _patch_required_ok(monkeypatch) -> None:
    async def ok(*_args, **_kwargs) -> str:
        return "ok"

    monkeypatch.setattr("app.main._probe_postgres", ok)
    monkeypatch.setattr("app.main._probe_mongo", ok)
    monkeypatch.setattr("app.main._probe_nats", ok)
    monkeypatch.setattr("app.main._probe_litellm", ok)
    monkeypatch.setattr("app.main._probe_s3", ok)


async def _get_readyz(test_app):
    transport = httpx.ASGITransport(app=test_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get("/readyz")


async def test_readyz_includes_qdrant_ok(monkeypatch):
    test_app = create_app()
    _patch_required_ok(monkeypatch)

    async def ok_qdrant(_url: str) -> str:
        return "ok"

    monkeypatch.setattr("app.main._probe_qdrant", ok_qdrant)
    resp = await _get_readyz(test_app)
    body = resp.json()
    assert resp.status_code == 200
    assert body["checks"]["qdrant"] == "ok"


async def test_readyz_qdrant_down_is_degraded_not_failing(monkeypatch):
    test_app = create_app()
    _patch_required_ok(monkeypatch)

    async def down_qdrant(_url: str) -> str:
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr("app.main._probe_qdrant", down_qdrant)
    resp = await _get_readyz(test_app)
    body = resp.json()
    assert body["checks"]["qdrant"].startswith("degraded")
    assert resp.status_code == 200
