"""Feature-flag gating and uniform error envelopes for provider routes."""

import uuid
from types import SimpleNamespace

import pytest

from app.api.v1 import providers as providers_api

from .conftest import ADMIN_EMAIL, PLAINTEXT_KEY, client_request, make_user

ALL_ROUTES = [
    ("GET", "/api/v1/admin/providers"),
    ("PUT", "/api/v1/admin/providers/groq"),
    ("DELETE", "/api/v1/admin/providers/groq"),
    ("POST", "/api/v1/admin/providers/groq/test"),
    ("GET", "/api/v1/admin/providers/users/{uid}"),
    ("PUT", "/api/v1/admin/providers/users/{uid}/groq"),
    ("DELETE", "/api/v1/admin/providers/users/{uid}/groq"),
    ("GET", "/api/v1/providers/me"),
    ("PUT", "/api/v1/providers/me/groq"),
    ("DELETE", "/api/v1/providers/me/groq"),
    ("POST", "/api/v1/providers/me/groq/test"),
]


@pytest.mark.asyncio
async def test_disabled_flag_returns_404_for_every_route(
    monkeypatch, admin_env, clean_users_table, make_client
):
    monkeypatch.setattr(
        providers_api,
        "get_settings",
        lambda: SimpleNamespace(provider_credentials_enabled=False),
    )
    target, _ = await make_user(f"flag-{uuid.uuid4()}@example.com")
    admin, admin_token = await make_user(ADMIN_EMAIL)
    uid = str(target.id)

    transport = make_client()
    for method, path in ALL_ROUTES:
        path = path.format(uid=uid)
        kwargs = {"json": {"api_key": PLAINTEXT_KEY}} if method in {"PUT", "POST"} else {}
        resp = await client_request(
            transport, method, path, cookies={"ic_access": admin_token}, **kwargs
        )
        assert resp.status_code == 404, (method, path, resp.text)
        body = resp.json()
        assert body["code"] == "not_found"
        assert body["detail"]
        assert body["correlation_id"]


@pytest.mark.asyncio
async def test_disabled_flag_404_precedes_auth(
    monkeypatch, clean_users_table, make_client
):
    monkeypatch.setattr(
        providers_api,
        "get_settings",
        lambda: SimpleNamespace(provider_credentials_enabled=False),
    )
    transport = make_client()
    resp = await client_request(transport, "GET", "/api/v1/admin/providers")
    assert resp.status_code == 404, resp.text
    assert resp.json()["code"] == "not_found"


@pytest.mark.asyncio
async def test_error_envelopes_carry_request_id(
    monkeypatch, admin_env, clean_users_table, make_client
):
    _nonadmin, token = await make_user(f"env-{uuid.uuid4()}@example.com")
    request_id = "p2-req-12345678"
    transport = make_client()
    resp = await client_request(
        transport,
        "GET",
        "/api/v1/admin/providers",
        cookies={"ic_access": token},
        headers={"X-Request-ID": request_id},
    )
    assert resp.status_code == 403, resp.text
    body = resp.json()
    assert body["code"] == "forbidden"
    assert body["detail"] == "Admin access required"
    assert body["correlation_id"] == request_id
    assert resp.headers["X-Request-ID"] == request_id


@pytest.mark.asyncio
async def test_validation_error_envelope_has_no_echo(
    clean_users_table, make_client
):
    _user, token = await make_user(f"val-{uuid.uuid4()}@example.com")
    transport = make_client()
    resp = await client_request(
        transport,
        "PUT",
        "/api/v1/providers/me/nim",
        cookies={"ic_access": token},
        json={"api_key": ""},
        headers={"X-Request-ID": "p2-val-87654321"},
    )
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert "detail" in body and "code" in body and "correlation_id" in body
    assert body["code"] == "validation_error"
    assert body["correlation_id"] == "p2-val-87654321"
    assert all("input" not in err for err in body["detail"])
