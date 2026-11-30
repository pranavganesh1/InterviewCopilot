"""Bearer access tokens and rotating refresh tokens for mobile clients."""

import uuid

import httpx

from app.core.security import IC_ACCESS_COOKIE, create_access_token
from app.db.sqlalchemy import SessionFactory
from app.flags import override_for_tests
from app.main import create_app
from app.models.user import User
from app.services.token_service import issue_pair


async def _add_user(email: str) -> uuid.UUID:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=email, name="Student")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


def _client():
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()),
        base_url="http://test",
    )


async def test_bearer_access_token_authenticates(clean_users_table):
    user_id = await _add_user(f"bearer-{uuid.uuid4()}@example.com")
    token = create_access_token(str(user_id))
    async with _client() as client:
        resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["id"] == str(user_id)


async def test_bearer_wins_over_cookie_for_different_user(clean_users_table):
    cookie_user = await _add_user(f"cookie-{uuid.uuid4()}@example.com")
    bearer_user = await _add_user(f"mobile-{uuid.uuid4()}@example.com")
    async with _client() as client:
        client.cookies.set(IC_ACCESS_COOKIE, create_access_token(str(cookie_user)))
        resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {create_access_token(str(bearer_user))}"},
        )
    assert resp.status_code == 200
    assert resp.json()["id"] == str(bearer_user)


async def test_bearer_ignored_when_flag_off(clean_users_table):
    cookie_user = await _add_user(f"cookie-{uuid.uuid4()}@example.com")
    bearer_user = await _add_user(f"mobile-{uuid.uuid4()}@example.com")
    with override_for_tests(bearer_auth=False):
        async with _client() as client:
            client.cookies.set(IC_ACCESS_COOKIE, create_access_token(str(cookie_user)))
            resp = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {create_access_token(str(bearer_user))}"},
            )
    assert resp.status_code == 200
    assert resp.json()["id"] == str(cookie_user)


async def test_google_token_exchange_issues_pair(clean_users_table, monkeypatch):
    email = f"google-{uuid.uuid4()}@example.com"

    async def fake_verify(_token: str) -> dict:
        return {"sub": f"gsub-{uuid.uuid4()}", "email": email, "name": "G"}

    monkeypatch.setattr("app.api.v1.auth.verify_google_id_token", fake_verify)
    async with _client() as client:
        resp = await client.post("/api/v1/auth/token/google", json={"id_token": "stub"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["expires_in"] > 0


async def test_refresh_rotation_returns_new_pair(clean_users_table):
    user_id = await _add_user(f"rot-{uuid.uuid4()}@example.com")
    async with SessionFactory() as db:
        first = await issue_pair(db, user_id)
    async with _client() as client:
        resp = await client.post(
            "/api/v1/auth/token/refresh",
            json={"refresh_token": first.refresh_token},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["refresh_token"] != first.refresh_token
    assert body["access_token"]


async def test_refresh_reuse_revokes_family(clean_users_table):
    user_id = await _add_user(f"reuse-{uuid.uuid4()}@example.com")
    async with SessionFactory() as db:
        first = await issue_pair(db, user_id)
    async with _client() as client:
        rotated = await client.post(
            "/api/v1/auth/token/refresh",
            json={"refresh_token": first.refresh_token},
        )
        newest = rotated.json()["refresh_token"]
        reused = await client.post(
            "/api/v1/auth/token/refresh",
            json={"refresh_token": first.refresh_token},
        )
        after = await client.post(
            "/api/v1/auth/token/refresh",
            json={"refresh_token": newest},
        )
    assert reused.status_code == 401
    assert reused.json()["detail"] == "refresh_reuse_detected"
    assert after.status_code == 401
    assert after.json()["detail"] == "refresh_reuse_detected"
