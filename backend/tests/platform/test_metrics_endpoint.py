"""The scrape endpoint is mounted on the API."""

import httpx

from app.main import app


async def test_metrics_endpoint_exposes_counters():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/metrics")
    assert resp.status_code == 200
    assert "ic_http_requests_total" in resp.text
