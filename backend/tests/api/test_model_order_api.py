"""User model-order routes, key routes with base_url, and the decided /auth/me fields."""

import pytest

from app.gateway.llm import LLMCause, LLMGatewayError
from app.llm_access import SYSTEM, OrderEntry, save_order
from tests.api.conftest import call, make_user, save_key

pytestmark = pytest.mark.asyncio

GEMINI_KEY = "AIzaSyOrderApiTestKey1234567"
ENTRY = {"provider": "gemini", "model": "gemini-flash-latest", "enabled": True}


async def test_order_requires_auth():
    for method, path in (
        ("GET", "/providers/me/order"),
        ("PUT", "/providers/me/order"),
        ("POST", "/providers/me/order/test"),
    ):
        response = await call(method, path, json={"entries": []} if method == "PUT" else None)
        assert response.status_code == 401, (method, path)


async def test_empty_order_for_an_unpaid_user_reports_decided_facts():
    user = await make_user()
    body = (await call("GET", "/providers/me/order", user)).json()
    assert body == {
        "entries": [],
        "uses_admin_default": True,
        "can_use_admin": False,
        "selectable_providers": [],
        "has_usable_model": False,
    }


async def test_selectable_providers_follow_the_users_keys_and_paid_status():
    user = await make_user()
    await save_key("gemini", GEMINI_KEY, user.id)
    body = (await call("GET", "/providers/me/order", user)).json()
    assert body["selectable_providers"] == ["gemini"]
    paid = await make_user(paid=True)
    body = (await call("GET", "/providers/me/order", paid)).json()
    assert body["can_use_admin"] is True
    assert set(body["selectable_providers"]) == {"groq", "gemini", "openrouter", "nim"}


async def test_put_order_round_trips_and_trims_the_model():
    user = await make_user()
    await save_key("gemini", GEMINI_KEY, user.id)
    response = await call(
        "PUT",
        "/providers/me/order",
        user,
        json={"entries": [{"provider": "gemini", "model": "  gemini-flash-latest  "}]},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["entries"] == [ENTRY]
    assert body["uses_admin_default"] is False
    assert body["has_usable_model"] is True
    assert (await call("GET", "/providers/me/order", user)).json()["entries"] == [ENTRY]


@pytest.mark.parametrize(
    "entries",
    [
        [ENTRY] * 11,
        [{"provider": "not-a-provider", "model": "m"}],
        [{"provider": "groq", "model": ""}],
        [{"provider": "groq", "model": "   "}],
        [{"provider": "groq", "model": "x" * 201}],
    ],
)
async def test_put_order_validation(entries):
    user = await make_user()
    response = await call("PUT", "/providers/me/order", user, json={"entries": entries})
    assert response.status_code == 422


async def test_ten_entries_are_allowed():
    user = await make_user(paid=True)
    entries = [{"provider": "groq", "model": f"m{i}"} for i in range(10)]
    response = await call("PUT", "/providers/me/order", user, json={"entries": entries})
    assert response.status_code == 200
    assert len(response.json()["entries"]) == 10


async def test_order_mutations_need_the_csrf_echo_for_cookie_sessions():
    user = await make_user()
    for method, path, body in (
        ("PUT", "/providers/me/order", {"entries": []}),
        ("POST", "/providers/me/order/test", ENTRY),
    ):
        response = await call(method, path, user, versioned=True, json=body)
        assert response.status_code == 403, path


async def test_entry_test_reports_ok_through_the_real_resolution(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    user = await make_user()
    await save_key("gemini", GEMINI_KEY, user.id)
    response = await call("POST", "/providers/me/order/test", user, json=ENTRY)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["provider"], body["ok"], body["error"]) == ("gemini", True, None)


async def test_entry_test_without_a_key_is_not_configured():
    user = await make_user()
    response = await call("POST", "/providers/me/order/test", user, json=ENTRY)
    body = response.json()
    assert (body["ok"], body["error"]) == (False, "not_configured")


async def test_entry_test_reports_the_error_class_only(monkeypatch):
    user = await make_user()
    await save_key("gemini", GEMINI_KEY, user.id)

    async def failing(*args, **kwargs):
        raise LLMGatewayError(f"HTTP 401 {GEMINI_KEY}", cause=LLMCause.auth_failed)

    monkeypatch.setattr("app.gateway.llm.chat_completion", failing)
    response = await call("POST", "/providers/me/order/test", user, json=ENTRY)
    body = response.json()
    assert (body["ok"], body["error"]) == (False, "auth_failed")
    assert GEMINI_KEY not in response.text


async def test_paid_user_entry_test_uses_the_admin_key(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    paid = await make_user(paid=True)
    await save_key("gemini", "AIzaSyAdminKeyOrderApi123456")
    await save_order(None, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    body = (await call("POST", "/providers/me/order/test", paid, json=ENTRY)).json()
    assert body["ok"] is True
    assert SYSTEM is not None


async def test_saving_an_order_resumes_needs_key_jobs(monkeypatch):
    from app.db.sqlalchemy import SessionFactory
    from app.models.track import Track

    published: list[str] = []

    async def publish(track_id, user_id):
        published.append(str(track_id))
        return True

    monkeypatch.setattr("app.services.events.publish_track_authoring_job", publish)
    user = await make_user()
    await save_key("gemini", GEMINI_KEY, user.id)
    async with SessionFactory() as db:
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="needs_key")
        db.add(track)
        await db.commit()
        await db.refresh(track)
    response = await call("PUT", "/providers/me/order", user, json={"entries": [ENTRY]})
    assert response.status_code == 200
    assert published == [str(track.id)]
    async with SessionFactory() as db:
        assert (await db.get(Track, track.id)).brief_status == "authoring"


async def test_local_provider_is_admin_only_for_users():
    """A user-chosen base URL would make the server fetch internal addresses (SSRF)."""
    user = await make_user()
    saved = await call(
        "PUT", "/providers/me/local", user, json={"base_url": "http://postgres:5432/"}
    )
    assert saved.status_code == 403
    assert saved.json()["code"] == "provider_admin_only"
    tested = await call(
        "POST", "/providers/me/local/test", user, json={"base_url": "http://postgres:5432/"}
    )
    assert tested.status_code == 403
    listed = (await call("GET", "/providers/me", user)).json()
    assert "local" not in listed["configurable_providers"]
    assert {"groq", "gemini", "openrouter", "nim"} <= set(listed["configurable_providers"])
    order = (await call("GET", "/providers/me/order", user)).json()
    assert "local" not in order["selectable_providers"]
    ordered = await call(
        "PUT",
        "/providers/me/order",
        user,
        json={"entries": [{"provider": "local", "model": "llama3.1:8b"}]},
    )
    assert ordered.status_code == 422
    assert ordered.json()["code"] == "provider_not_selectable"
    paid = await make_user(paid=True)
    assert (
        "local"
        not in (await call("GET", "/providers/me/order", paid)).json()["selectable_providers"]
    )


async def test_a_stored_user_local_credential_is_never_resolved():
    from sqlalchemy import update

    from app.db.sqlalchemy import SessionFactory
    from app.llm_access import LlmNotConfigured, OrderEntry, resolve_chain, save_order
    from app.models.provider_credential import ProviderCredentialRow
    from app.providers import ProviderCredential, upsert_credential

    user = await make_user()
    async with SessionFactory() as db:  # bypass the API: even a row that got in is ignored
        await upsert_credential(
            db,
            credential=ProviderCredential(provider="local", base_url="http://internal:9/v1"),
            user_id=user.id,
        )
        await db.execute(update(ProviderCredentialRow).values(enabled=True))
        await db.commit()
    await save_order(user.id, [OrderEntry(provider="local", model="llama3.1:8b")])
    with pytest.raises(LlmNotConfigured):
        await resolve_chain(user.id)


async def test_admin_configures_and_tests_the_local_provider(admin_env):
    from tests.api.conftest import ADMIN_EMAIL

    admin = await make_user(email=ADMIN_EMAIL)
    response = await call(
        "PUT",
        "/admin/providers/local",
        admin,
        json={"base_url": "http://host.docker.internal:11434/v1"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["base_url"] == "http://host.docker.internal:11434/v1"
    assert body["key_hint"] == ""
    listed = (await call("GET", "/admin/providers", admin)).json()
    assert "local" in listed["configurable_providers"]
    assert listed["credentials"][0]["base_url"] == "http://host.docker.internal:11434/v1"
    # Omitting the base URL on a later save keeps the stored one.
    again = await call("PUT", "/admin/providers/local", admin, json={"enabled": False})
    assert again.json()["base_url"] == "http://host.docker.internal:11434/v1"
    assert (await call("PUT", "/admin/providers/local", admin, json={})).status_code == 200
    order = (await call("GET", "/providers/me/order", admin)).json()
    assert "local" in order["selectable_providers"]


async def test_admin_local_validation_and_scheme_check(admin_env):
    from tests.api.conftest import ADMIN_EMAIL

    admin = await make_user(email=ADMIN_EMAIL)
    assert (await call("PUT", "/admin/providers/local", admin, json={})).status_code == 422
    bad = await call("PUT", "/admin/providers/local", admin, json={"base_url": "ftp://nope"})
    assert bad.status_code == 422
    hosted = await call(
        "PUT",
        "/admin/providers/gemini",
        admin,
        json={"api_key": GEMINI_KEY, "base_url": "http://x"},
    )
    assert hosted.status_code == 422
    probe = await call(
        "POST", "/admin/providers/local/test", admin, json={"base_url": "file:///etc/passwd"}
    )
    assert probe.status_code == 422
    assert probe.json()["code"] == "invalid_base_url"
    target = await make_user()
    override = await call(
        "PUT",
        f"/admin/providers/users/{target.id}/local",
        admin,
        json={"base_url": "http://x/v1"},
    )
    assert override.status_code == 422


async def test_local_connection_test_uses_the_stored_base_url(admin_env):
    from tests.api.conftest import ADMIN_EMAIL

    admin = await make_user(email=ADMIN_EMAIL)
    await call("PUT", "/admin/providers/local", admin, json={"base_url": "http://h:11434/v1"})
    seen: list = []

    async def probe(*, provider, api_key, base_url=None):
        seen.append((provider, api_key, base_url))

        class Result:
            ok = True
            error_label = None

        return Result()

    import httpx

    from app.api.v1 import providers as providers_api
    from app.core.security import create_access_token
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[providers_api.get_connection_probe] = lambda: probe
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": create_access_token(str(admin.id))},
    ) as client:
        response = await client.post("/api/v1/admin/providers/local/test", json={})
    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert seen == [("local", None, "http://h:11434/v1")]


async def test_auth_me_returns_decided_access_values():
    free = await make_user()
    body = (await call("GET", "/auth/me", free)).json()
    assert body["is_paid"] is False
    assert body["onboarding_access"] == "default"
    assert body["may_use_admin_keys"] is False
    assert body["onboarding_uses_admin_keys"] is True
    paid = await make_user(paid=True)
    body = (await call("GET", "/auth/me", paid)).json()
    assert (body["is_paid"], body["may_use_admin_keys"]) == (True, True)
