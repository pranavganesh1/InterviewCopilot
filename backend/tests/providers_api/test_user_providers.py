"""User self-service BYOK routes (/api/v1/providers/me)."""

import json
import uuid

import pytest

from .conftest import PLAINTEXT_KEY, client_request, make_user

ME_PREFIX = "/api/v1/providers/me"


def _assert_envelope(response, status, code):
    assert response.status_code == status, response.text
    body = response.json()
    assert "detail" in body
    assert body["code"] == code
    assert isinstance(body["correlation_id"], str) and body["correlation_id"]
    return body


@pytest.mark.asyncio
async def test_user_routes_require_auth(clean_users_table, make_client):
    transport = make_client()
    paths = [
        ("GET", ME_PREFIX),
        ("PUT", f"{ME_PREFIX}/groq"),
        ("DELETE", f"{ME_PREFIX}/groq"),
        ("POST", f"{ME_PREFIX}/groq/test"),
    ]
    for method, path in paths:
        kwargs = {"json": {"api_key": PLAINTEXT_KEY}} if method in {"PUT", "POST"} else {}
        resp = await client_request(transport, method, path, **kwargs)
        _assert_envelope(resp, 401, "unauthorized")


@pytest.mark.asyncio
async def test_user_byok_crud_masked(clean_users_table, make_client, fake_backend):
    user, token = await make_user(f"byok-{uuid.uuid4()}@example.com")
    transport = make_client()

    empty = await client_request(transport, "GET", ME_PREFIX, cookies={"ic_access": token})
    assert empty.status_code == 200, empty.text
    assert empty.json()["credentials"] == []

    put = await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/groq",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY, "model_alias": "my-model", "enabled": False},
    )
    assert put.status_code == 200, put.text
    body = put.json()
    assert body["provider"] == "groq"
    assert body["key_hint"] == "9876"
    assert body["model_alias"] == "my-model"
    assert body["enabled"] is False
    assert PLAINTEXT_KEY not in put.text
    assert "encrypted_key" not in body

    listed = await client_request(transport, "GET", ME_PREFIX, cookies={"ic_access": token})
    assert listed.status_code == 200, listed.text
    assert any(c["provider"] == "groq" for c in listed.json()["credentials"])
    assert "PLAINTEXTSECRET" not in listed.text

    deleted = await client_request(
        transport, "DELETE", f"{ME_PREFIX}/groq", cookies={"ic_access": token}
    )
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["status"] == "deleted"

    missing = await client_request(
        transport, "DELETE", f"{ME_PREFIX}/groq", cookies={"ic_access": token}
    )
    _assert_envelope(missing, 404, "credential_not_found")


@pytest.mark.asyncio
async def test_user_cannot_edit_another_users_key(clean_users_table, make_client, fake_backend):
    alice, alice_token = await make_user(f"alice-{uuid.uuid4()}@example.com")
    bob, bob_token = await make_user(f"bob-{uuid.uuid4()}@example.com")
    fake_backend.seed_user(bob.id, "groq", "gsk_BOBSECRET0001")

    transport = make_client()
    put = await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/groq",
        cookies={"ic_access": alice_token},
        json={"api_key": "gsk_ALICESECRET0002"},
    )
    assert put.status_code == 200, put.text
    assert fake_backend.user_creds[(str(bob.id), "groq")].key_hint == "0001"
    assert fake_backend.user_creds[(str(alice.id), "groq")].key_hint == "0002"

    listed = await client_request(transport, "GET", ME_PREFIX, cookies={"ic_access": alice_token})
    assert listed.status_code == 200, listed.text
    creds = listed.json()["credentials"]
    assert all(c["key_hint"] == "0002" for c in creds)
    assert "BOBSECRET" not in listed.text

    bob_list = await client_request(transport, "GET", ME_PREFIX, cookies={"ic_access": bob_token})
    assert any(c["key_hint"] == "0001" for c in bob_list.json()["credentials"])

    # A normal user cannot reach the admin per-user surface for their own id.
    admin_path = f"/api/v1/admin/providers/users/{bob.id}/groq"
    forbidden = await client_request(
        transport,
        "PUT",
        admin_path,
        cookies={"ic_access": alice_token},
        json={"api_key": "gsk_ALICESECRET0002"},
    )
    _assert_envelope(forbidden, 403, "forbidden")


@pytest.mark.asyncio
async def test_user_invalid_provider_and_prefix(clean_users_table, make_client):
    _user, token = await make_user(f"invalid-{uuid.uuid4()}@example.com")
    transport = make_client()

    bad_provider = await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/bogus",
        cookies={"ic_access": token},
        json={"api_key": "gsk_valid1234"},
    )
    _assert_envelope(bad_provider, 404, "provider_not_found")

    bad_prefix = await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/gemini",
        cookies={"ic_access": token},
        json={"api_key": "gsk-wrong-prefix"},
    )
    _assert_envelope(bad_prefix, 422, "invalid_key_prefix")

    missing_body = await client_request(
        transport, "PUT", f"{ME_PREFIX}/groq", cookies={"ic_access": token}, json={}
    )
    body = _assert_envelope(missing_body, 422, "validation_error")
    assert all("input" not in err for err in body["detail"])


@pytest.mark.asyncio
async def test_user_test_connection_masked(clean_users_table, make_client, fake_probe):
    _user, token = await make_user(f"testconn-{uuid.uuid4()}@example.com")
    transport = make_client()

    ok = await client_request(
        transport,
        "POST",
        f"{ME_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["ok"] is True
    assert PLAINTEXT_KEY not in ok.text
    assert fake_probe.calls[-1] == ("groq", PLAINTEXT_KEY)

    leaked = await client_request(
        transport,
        "POST",
        f"{ME_PREFIX}/nim/test",
        cookies={"ic_access": token},
        json={"api_key": "nvapi-badtext"},
    )
    body = leaked.json()
    assert body["ok"] is False
    assert body["error_label"] == "ConnectionError"
    assert "secret42" not in leaked.text


@pytest.mark.asyncio
async def test_user_test_uses_stored_key_when_body_omits_it(
    clean_users_table, make_client, fake_backend, fake_probe
):
    user, token = await make_user(f"stored-{uuid.uuid4()}@example.com")
    fake_backend.seed_user(user.id, "groq", "gsk_STOREDSECRET7788")
    transport = make_client()

    resp = await client_request(
        transport,
        "POST",
        f"{ME_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["ok"] is True
    assert fake_probe.calls[-1] == ("groq", "gsk_STOREDSECRET7788")
    assert "STOREDSECRET" not in resp.text

    missing = await client_request(
        transport,
        "POST",
        f"{ME_PREFIX}/gemini/test",
        cookies={"ic_access": token},
        json={},
    )
    _assert_envelope(missing, 404, "credential_not_found")


@pytest.mark.asyncio
async def test_user_no_plaintext_in_logs(clean_users_table, make_client, log_spy):
    _user, token = await make_user(f"logs-{uuid.uuid4()}@example.com")
    transport = make_client()
    await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/groq",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    await client_request(
        transport,
        "POST",
        f"{ME_PREFIX}/groq/test",
        cookies={"ic_access": token},
        json={"api_key": PLAINTEXT_KEY},
    )
    await client_request(transport, "DELETE", f"{ME_PREFIX}/groq", cookies={"ic_access": token})
    assert log_spy.events, "expected provider audit events"
    raw = json.dumps(log_spy.events)
    assert PLAINTEXT_KEY not in raw
    assert "PLAINTEXTSECRET" not in raw
    for _event, fields in log_spy.events:
        assert fields.get("module") == "providers"


@pytest.mark.asyncio
async def test_user_can_change_alias_without_resending_key(clean_users_table, make_client):
    _user, token = await make_user(f"keep-{uuid.uuid4()}@example.com")
    transport = make_client()
    cookies = {"ic_access": token}

    first = await client_request(
        transport, "PUT", f"{ME_PREFIX}/groq", cookies=cookies, json={"api_key": PLAINTEXT_KEY}
    )
    assert first.status_code == 200, first.text

    update = await client_request(
        transport,
        "PUT",
        f"{ME_PREFIX}/groq",
        cookies=cookies,
        json={"model_alias": "groq/other-model", "enabled": False},
    )
    assert update.status_code == 200, update.text
    assert update.json()["model_alias"] == "groq/other-model"
    assert update.json()["enabled"] is False
    assert update.json()["key_hint"] == first.json()["key_hint"]
