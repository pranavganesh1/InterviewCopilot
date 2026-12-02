"""Cookie token lifecycle: versioning, refresh rotation and reuse detection.

All tests drive the real OAuth callback + cookie pair so DB state and cookies
match production. Raw token values are never logged or printed.
"""

import uuid
from collections.abc import Callable
from typing import NamedTuple

import httpx
import jwt
import pytest
from sqlalchemy import text
from starlette.responses import Response as StarletteResponse

from app.core.security import IC_ACCESS_COOKIE, IC_REFRESH_COOKIE
from app.db.sqlalchemy import SessionFactory
from app.main import create_app


class Login(NamedTuple):
    user_id: str
    access: str
    refresh: str
    response: httpx.Response


@pytest.fixture
def make_client(monkeypatch):
    """App with a deterministic Google exchange; fresh client per call (no jar carry-over)."""
    app = create_app()

    async def fake_exchange(request):
        return {
            "userinfo": {
                "sub": f"google-sub-{uuid.uuid4()}",
                "email": f"student-{uuid.uuid4()}@example.com",
                "name": "Student",
                "picture": None,
            }
        }

    monkeypatch.setattr(app.state.oauth.google, "authorize_access_token", fake_exchange)
    transport = httpx.ASGITransport(app=app)

    def build(**kwargs):
        return httpx.AsyncClient(transport=transport, base_url="http://test", **kwargs)

    return build


def _claims(token: str) -> dict:
    # Inspection only — signature verification is exercised by the endpoints.
    return jwt.decode(token, options={"verify_signature": False})


async def _login(make_client: Callable[..., httpx.AsyncClient]) -> Login:
    async with make_client() as client:
        response = await client.get("/api/v1/auth/google/callback?code=abc&state=xyz")
    assert response.status_code == 303
    access = response.cookies[IC_ACCESS_COOKIE]
    refresh = response.cookies[IC_REFRESH_COOKIE]
    return Login(_claims(access)["sub"], access, refresh, response)


def _set_cookie_headers(response: httpx.Response, name: str) -> list[str]:
    get_list = getattr(response.headers, "get_list", None) or response.headers.getlist
    return [h for h in get_list("set-cookie") if h.startswith(f"{name}=")]


@pytest.mark.asyncio
async def test_logout_invalidates_access_and_refresh(make_client, clean_users_table):
    login = await _login(make_client)

    async with make_client() as client:
        before = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: login.access})
        assert before.status_code == 200

        out = await client.post(
            "/api/v1/auth/logout",
            cookies={IC_ACCESS_COOKIE: login.access, IC_REFRESH_COOKIE: login.refresh},
        )
    assert out.status_code == 200
    cleared = {h.split("=", 1)[0] for h in out.headers.get_list("set-cookie")}
    assert IC_ACCESS_COOKIE in cleared and IC_REFRESH_COOKIE in cleared

    async with make_client() as client:
        me = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: login.access})
        assert me.status_code == 401
    async with make_client() as client:
        refresh = await client.post(
            "/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: login.refresh}
        )
        assert refresh.status_code == 401


@pytest.mark.asyncio
async def test_token_version_bump_rejects_old_tokens(make_client, clean_users_table):
    login = await _login(make_client)

    async with make_client() as client:
        before = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: login.access})
        assert before.status_code == 200

    async with SessionFactory() as session:
        await session.execute(
            text("UPDATE users SET token_version = token_version + 1 WHERE id = :uid"),
            {"uid": uuid.UUID(login.user_id)},
        )
        await session.commit()
        version = await session.execute(
            text("SELECT token_version FROM users WHERE id = :uid"),
            {"uid": uuid.UUID(login.user_id)},
        )
        bumped_version = version.scalar_one()

    async with make_client() as client:
        stale = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: login.access})
        assert stale.status_code == 401

    from app.security.tokens import mint_access_token

    fresh = mint_access_token(login.user_id, bumped_version)
    async with make_client() as client:
        allowed = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: fresh})
        assert allowed.status_code == 200


@pytest.mark.asyncio
async def test_refresh_rotates(make_client, clean_users_table):
    login = await _login(make_client)
    old = _claims(login.refresh)

    async with make_client() as client:
        rotated = await client.post(
            "/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: login.refresh}
        )
    assert rotated.status_code == 200
    new_refresh = rotated.cookies[IC_REFRESH_COOKIE]
    new_access = rotated.cookies[IC_ACCESS_COOKIE]
    new = _claims(new_refresh)

    assert new["jti"] != old["jti"]
    assert new["fam"] == old["fam"]
    assert new["ver"] == old["ver"]

    async with make_client() as client:
        me = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: new_access})
        assert me.status_code == 200

    from app.models.refresh_token import RefreshTokenRow

    async with SessionFactory() as session:
        old_row = await session.get(RefreshTokenRow, old["jti"])
        assert old_row is not None and old_row.revoked is True
        assert old_row.replaced_by == new["jti"]


@pytest.mark.asyncio
async def test_refresh_reuse_revokes_family(make_client, clean_users_table):
    login = await _login(make_client)

    async with make_client() as client:
        first = await client.post(
            "/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: login.refresh}
        )
    assert first.status_code == 200
    new_refresh = first.cookies[IC_REFRESH_COOKIE]
    new_access = first.cookies[IC_ACCESS_COOKIE]

    # Replay the original (now revoked) jti — same family, but no longer current.
    async with make_client() as client:
        reuse = await client.post(
            "/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: login.refresh}
        )
    assert reuse.status_code == 401
    assert reuse.json()["code"] == "refresh_reuse_detected"

    # Theft response must kill the whole family, including the newest access token.
    async with make_client() as client:
        me = await client.get("/api/v1/auth/me", cookies={IC_ACCESS_COOKIE: new_access})
        assert me.status_code == 401
        again = await client.post("/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: new_refresh})
        assert again.status_code == 401


@pytest.mark.asyncio
async def test_cookie_flags(make_client, monkeypatch, clean_users_table):
    login = await _login(make_client)

    async with make_client() as client:
        rotated = await client.post(
            "/api/v1/auth/refresh", cookies={IC_REFRESH_COOKIE: login.refresh}
        )
    assert rotated.status_code == 200

    for response in (login.response, rotated):
        for name in (IC_ACCESS_COOKIE, IC_REFRESH_COOKIE):
            headers = _set_cookie_headers(response, name)
            assert len(headers) == 1
            header = headers[0]
            assert "HttpOnly" in header
            assert "SameSite=lax" in header
            # Local runs over plain HTTP, so Secure must be off.
            assert "Secure" not in header

    from app.api.v1 import auth as auth_module

    class _ProdSettings:
        app_env = "prod"
        access_token_ttl_minutes = 15
        refresh_token_ttl_days = 30

    monkeypatch.setattr(auth_module, "get_settings", lambda: _ProdSettings())
    prod_response = StarletteResponse(content=b"", status_code=200)
    auth_module._set_auth_cookies(prod_response, "access-value", "refresh-value")
    for name in (IC_ACCESS_COOKIE, IC_REFRESH_COOKIE):
        header = _set_cookie_headers(prod_response, name)[0]
        assert "HttpOnly" in header
        assert "SameSite=lax" in header
        assert "Secure" in header
