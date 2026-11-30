"""Old native clients are told to update. The web app sends no version header."""

import httpx

from app.core.config import get_settings
from app.main import create_app


async def test_client_version_too_old_426(monkeypatch):
    monkeypatch.setattr(get_settings(), "min_client_version", "1.0.0")
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as client:
        old = await client.get("/healthz", headers={"X-Client-Version": "0.9.0"})
        current = await client.get("/healthz", headers={"X-Client-Version": "1.0.0"})
        web = await client.get("/healthz")
    assert old.status_code == 426
    assert old.json()["detail"] == "client_update_required"
    assert current.status_code == 200
    assert web.status_code == 200
