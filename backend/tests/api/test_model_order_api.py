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
    assert set(body["selectable_providers"]) == {"groq", "gemini", "openrouter", "nim", "local"}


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
    user = await make_user()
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


async def test_local_key_route_takes_a_base_url_and_no_key():
    user = await make_user()
    response = await call(
        "PUT",
        "/providers/me/local",
        user,
        json={"base_url": "http://host.docker.internal:11434/v1"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["base_url"] == "http://host.docker.internal:11434/v1"
    assert body["key_hint"] == ""
    listed = (await call("GET", "/providers/me", user)).json()["credentials"]
    assert listed[0]["base_url"] == "http://host.docker.internal:11434/v1"
    # Omitting the base URL on a later save keeps the stored one.
    again = await call("PUT", "/providers/me/local", user, json={"enabled": False})
    assert again.status_code == 200
    assert again.json()["base_url"] == "http://host.docker.internal:11434/v1"


async def test_local_key_route_validation():
    user = await make_user()
    assert (await call("PUT", "/providers/me/local", user, json={})).status_code == 422
    bad = await call("PUT", "/providers/me/local", user, json={"base_url": "ftp://nope"})
    assert bad.status_code == 422
    hosted = await call(
        "PUT", "/providers/me/gemini", user, json={"api_key": GEMINI_KEY, "base_url": "http://x"}
    )
    assert hosted.status_code == 422


async def test_local_connection_test_uses_the_stored_base_url(monkeypatch):
    user = await make_user()
    await call("PUT", "/providers/me/local", user, json={"base_url": "http://h:11434/v1"})
    seen: list = []

    async def probe(*, provider, api_key, base_url=None):
        seen.append((provider, api_key, base_url))

        class Result:
            ok = True
            error_label = None

        return Result()

    from app.api.v1 import providers as providers_api
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[providers_api.get_connection_probe] = lambda: probe
    import httpx

    from app.core.security import create_access_token

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        cookies={"ic_access": create_access_token(str(user.id))},
    ) as client:
        response = await client.post("/api/v1/providers/me/local/test", json={})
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
