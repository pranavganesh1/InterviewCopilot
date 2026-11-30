"""Double-submit CSRF: only cookie-authenticated mutations need the token.

Tests drive the real OAuth cookie pair (versioned access token) so they mirror
a browser session. Raw token values are never logged or printed.
"""

import uuid

import httpx
import pytest

from app.core.config import get_settings
from app.core.security import IC_ACCESS_COOKIE
from app.main import create_app
from app.security.csrf import CSRF_COOKIE, CSRF_ERROR_CODE, CSRF_HEADER


@pytest.fixture
def make_client(monkeypatch):
    """App with a deterministic Google exchange; fresh client per call."""
    app = create_app()

    async def fake_exchange(request):
        return {
            "userinfo": {
                "sub": f"google-sub-{uuid.uuid4()}",
                "email": f"csrf-{uuid.uuid4()}@example.com",
                "name": "Student",
                "picture": None,
            }
        }

    monkeypatch.setattr(app.state.oauth.google, "authorize_access_token", fake_exchange)
    transport = httpx.ASGITransport(app=app)
    return lambda **kwargs: httpx.AsyncClient(transport=transport, base_url="http://test", **kwargs)


async def _login(make_client) -> str:
    async with make_client() as client:
        response = await client.get("/api/v1/auth/google/callback?code=abc&state=xyz")
    assert response.status_code == 303
    return response.cookies[IC_ACCESS_COOKIE]


async def _csrf_token(make_client) -> str:
    async with make_client() as client:
        response = await client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return response.cookies[CSRF_COOKIE]


def _set_cookie_header(response: httpx.Response, name: str) -> str:
    matches = [
        value for value in response.headers.get_list("set-cookie") if value.startswith(f"{name}=")
    ]
    assert len(matches) == 1
    return matches[0].lower()


@pytest.mark.asyncio
async def test_csrf_cookie_flags(make_client, monkeypatch):
    async with make_client() as client:
        local = await client.get("/api/v1/auth/csrf")
    assert local.status_code == 200
    header = _set_cookie_header(local, CSRF_COOKIE)
    assert "httponly" not in header
    assert "samesite=lax" in header
    assert "secure" not in header
    assert local.cookies[CSRF_COOKIE]

    monkeypatch.setattr(get_settings(), "app_env", "prod")
    async with make_client() as client:
        prod = await client.get("/api/v1/auth/csrf")
    assert "secure" in _set_cookie_header(prod, CSRF_COOKIE)


@pytest.mark.asyncio
async def test_csrf_cookie_is_random(make_client):
    first = await _csrf_token(make_client)
    second = await _csrf_token(make_client)
    assert first and second and first != second


@pytest.mark.asyncio
async def test_mutation_without_csrf_is_rejected(make_client, clean_users_table):
    access = await _login(make_client)
    token = await _csrf_token(make_client)
    async with make_client() as client:
        response = await client.patch(
            "/api/v1/auth/me",
            json={"name": "Should not stick"},
            cookies={IC_ACCESS_COOKIE: access, CSRF_COOKIE: token},
        )
    assert response.status_code == 403
    body = response.json()
    assert body["code"] == CSRF_ERROR_CODE
    assert isinstance(body["detail"], str)
    assert body["correlation_id"]


@pytest.mark.asyncio
async def test_mutation_with_mismatched_csrf_is_rejected(make_client, clean_users_table):
    access = await _login(make_client)
    token = await _csrf_token(make_client)
    async with make_client() as client:
        response = await client.patch(
            "/api/v1/auth/me",
            json={"name": "Should not stick"},
            cookies={IC_ACCESS_COOKIE: access, CSRF_COOKIE: token},
            headers={CSRF_HEADER: "not-the-cookie-value"},
        )
    assert response.status_code == 403
    assert response.json()["code"] == CSRF_ERROR_CODE


@pytest.mark.asyncio
async def test_mutation_with_valid_csrf_succeeds(make_client, clean_users_table):
    access = await _login(make_client)
    token = await _csrf_token(make_client)
    async with make_client() as client:
        response = await client.patch(
            "/api/v1/auth/me",
            json={"name": "CSRF OK"},
            cookies={IC_ACCESS_COOKIE: access, CSRF_COOKIE: token},
            headers={CSRF_HEADER: token},
        )
    assert response.status_code == 200
    assert response.json()["name"] == "CSRF OK"


@pytest.mark.asyncio
async def test_bearer_request_is_exempt(make_client, clean_users_table):
    access = await _login(make_client)
    # No cookies and no CSRF header: bearer auth is not ambient browser auth.
    async with make_client() as client:
        response = await client.patch(
            "/api/v1/auth/me",
            json={"name": "Bearer OK"},
            headers={"Authorization": f"Bearer {access}"},
        )
    assert response.status_code == 200
    assert response.json()["name"] == "Bearer OK"
