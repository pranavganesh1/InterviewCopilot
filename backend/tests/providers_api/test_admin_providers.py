"""Admin global + per-user provider credential routes."""

import json
import uuid

import pytest

from .conftest import PLAINTEXT_KEY, client_request, make_user

ADMIN_PREFIX = "/api/v1/admin/providers"


def _assert_envelope(response, status, code):
    assert response.status_code == status, response.text
    body = response.json()
    assert "detail" in body
    assert body["code"] == code
    assert isinstance(body["correlation_id"], str) and body["correlation_id"]
    return body


@pytest.mark.asyncio
async def test_admin_endpoints_require_admin(admin_env, clean_users_table, make_client):
    target, _ = await make_user(f"target-{uuid.uuid4()}@example.com")
    uid = str(target.id)
    paths = [
        ("GET", ADMIN_PREFIX),
        ("PUT", f"{ADMIN_PREFIX}/groq"),
        ("DELETE", f"{ADMIN_PREFIX}/groq"),
        ("POST", f"{ADMIN_PREFIX}/groq/test"),
        ("GET", f"{ADMIN_PREFIX}/users/{uid}"),
        ("PUT", f"{ADMIN_PREFIX}/users/{uid}/groq"),
        ("DELETE", f"{ADMIN_PREFIX}/users/{uid}/groq"),
    ]
    transport = make_client()
    for method, path in paths:
        kwargs = {"json": {"api_key": PLAINTEXT_KEY}} if method == "PUT" else {}
        logged_out = await client_request(transport, method, path, **kwargs)
        _assert_envelope(logged_out, 401, "unauthorized")

    _nonadmin, nonadmin_token = await make_user(f"nonadmin-{uuid.uuid4()}@example.com")
    for method, path in paths:
        kwargs = {"json": {"api_key": PLAINTEXT_KEY}} if method == "PUT" else {}
        forbidden = await client_request(
            transport, method, path, cookies={"ic_access": nonadmin_token}, **kwargs
        )
        body = _assert_envelope(forbidden, 403, "forbidden")
        assert "admin" in body["detail"].lower()


@pytest.mark.asyncio
async def test_admin_global_upsert_list_delete_masked(
    admin_env, clean_users_table, make_client, fake_backend
):
    admin, token = await make_user("p2-admin@example.com")
    transport = make_client()

    put = await client_request(
        transport,
        "PUT",
        f"{ADMIN_PREFIX}/groq",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY, "model_alias": "groq/llama", "enabled": True},
    )
    assert put.status_code == 200, put.text
    body = put.json()
    assert body["provider"] == "groq"
    assert body["key_hint"] == "9876"
    assert body["model_alias"] == "groq/llama"
    assert body["enabled"] is True
    assert PLAINTEXT_KEY not in put.text
    assert "PLAINTEXTSECRET" not in put.text
    assert "encrypted_key" not in body

    listed = await client_request(
        transport, "GET", ADMIN_PREFIX, cookies={"ic_access": token}
    )
    assert listed.status_code == 200, listed.text
    listed_body = listed.json()
    creds = listed_body["credentials"]
    assert any(c["provider"] == "groq" and c["key_hint"] == "9876" for c in creds)
    assert PLAINTEXT_KEY not in listed.text
    assert "PLAINTEXTSECRET" not in listed.text

    deleted = await client_request(
        transport, "DELETE", f"{ADMIN_PREFIX}/groq", cookies={"ic_access": token}
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["status"] == "deleted"

    again = await client_request(
        transport, "DELETE", f"{ADMIN_PREFIX}/groq", cookies={"ic_access": token}
    )
    _assert_envelope(again, 404, "credential_not_found")

    listed_after = await client_request(
        transport, "GET", ADMIN_PREFIX, cookies={"ic_access": token}
    )
    assert listed_after.json()["credentials"] == []


@pytest.mark.asyncio
async def test_admin_per_user_upsert_list_delete(
    admin_env, clean_users_table, make_client, fake_backend
):
    _admin, token = await make_user("p2-admin@example.com")
    target, _ = await make_user(f"target-{uuid.uuid4()}@example.com")

    transport = make_client()
    uid = str(target.id)
    put = await client_request(
        transport,
        "PUT",
        f"{ADMIN_PREFIX}/users/{uid}/gemini",
        cookies={"ic_access": token},
        json={"api_key": "AIzaPerUserSecret4321"},
    )
    assert put.status_code == 200, put.text
    assert put.json()["key_hint"] == "4321"
    assert "AIzaPerUserSecret4321" not in put.text

    listed = await client_request(
        transport, "GET", f"{ADMIN_PREFIX}/users/{uid}", cookies={"ic_access": token}
    )
    assert listed.status_code == 200, listed.text
    assert any(c["provider"] == "gemini" for c in listed.json()["credentials"])

    deleted = await client_request(
        transport,
        "DELETE",
        f"{ADMIN_PREFIX}/users/{uid}/gemini",
        cookies={"ic_access": token},
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["status"] == "deleted"

    missing = await client_request(
        transport,
        "DELETE",
        f"{ADMIN_PREFIX}/users/{uid}/gemini",
        cookies={"ic_access": token},
    )
    _assert_envelope(missing, 404, "credential_not_found")

    unknown_user = await client_request(
        transport,
        "GET",
        f"{ADMIN_PREFIX}/users/{uuid.uuid4()}",
        cookies={"ic_access": token},
    )
    _assert_envelope(unknown_user, 404, "user_not_found")


@pytest.mark.asyncio
async def test_admin_invalid_provider_and_prefix(admin_env, clean_users_table, make_client):
    _admin, token = await make_user("p2-admin@example.com")
    transport = make_client()

    bad_provider = await client_request(
        transport,
        "PUT",
        f"{ADMIN_PREFIX}/not-a-provider",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    body = _assert_envelope(bad_provider, 404, "provider_not_found")
    assert "not-a-provider" not in json.dumps(body)

    bad_prefix = await client_request(
        transport,
        "PUT",
        f"{ADMIN_PREFIX}/groq",
        cookies={"ic_access": token},
        json={"api_key": "totally-wrong-prefix"},
    )
    body = _assert_envelope(bad_prefix, 422, "invalid_key_prefix")
    assert "totally-wrong-prefix" not in json.dumps(body)


@pytest.mark.asyncio
async def test_admin_test_connection_never_echoes_provider_text(
    admin_env, clean_users_table, make_client, fake_probe
):
    _admin, token = await make_user("p2-admin@example.com")
    transport = make_client()

    ok = await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["ok"] is True
    assert fake_probe.calls[-1] == ("groq", PLAINTEXT_KEY)

    leaked = await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/openrouter/test",
        cookies={"ic_access": token},
        json={"api_key": "sk-or-v1-badtext"},
    )
    assert leaked.status_code == 200, leaked.text
    body = leaked.json()
    assert body["ok"] is False
    assert body["error_label"] == "ConnectionError"
    assert "secret42" not in leaked.text
    assert "provider said" not in leaked.text
    assert "sk-or-v1-badtext" not in leaked.text

    failed = await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/nim/test",
        cookies={"ic_access": token},
        json={"api_key": "nvapi-failed"},
    )
    assert failed.json()["ok"] is False
    assert failed.json()["error_label"] == "ConnectionError"


@pytest.mark.asyncio
async def test_admin_test_uses_stored_global_key_when_body_omits_it(
    admin_env, clean_users_table, make_client, fake_backend, fake_probe
):
    _admin, token = await make_user("p2-admin@example.com")
    fake_backend.seed_global("groq", "gsk_GLOBALSTORED5566")
    transport = make_client()

    ok = await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["ok"] is True
    assert fake_probe.calls[-1] == ("groq", "gsk_GLOBALSTORED5566")
    assert "GLOBALSTORED" not in ok.text

    missing = await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/nim/test",
        cookies={"ic_access": token},
        json={},
    )
    _assert_envelope(missing, 404, "credential_not_found")


@pytest.mark.asyncio
async def test_admin_no_plaintext_in_logs(
    admin_env, clean_users_table, make_client, log_spy
):
    _admin, token = await make_user("p2-admin@example.com")
    transport = make_client()
    await client_request(
        transport,
        "PUT",
        f"{ADMIN_PREFIX}/groq",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    await client_request(
        transport, "DELETE", f"{ADMIN_PREFIX}/groq", cookies={"ic_access": token}
    )
    await client_request(
        transport,
        "POST",
        f"{ADMIN_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    assert log_spy.events, "expected provider audit events"
    raw = json.dumps(log_spy.events)
    assert PLAINTEXT_KEY not in raw
    assert "PLAINTEXTSECRET" not in raw
    for _event, fields in log_spy.events:
        assert fields.get("module") == "providers"
