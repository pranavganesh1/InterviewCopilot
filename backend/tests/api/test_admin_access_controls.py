"""Admin routes: default model order, embedding model, onboarding switch, user access."""

import pytest
from sqlalchemy import select

from app.db.sqlalchemy import SessionFactory
from app.llm_access import OrderEntry, get_free_onboarding, save_order, set_paid
from app.models.track import Track
from app.models.user import User
from tests.api.conftest import ADMIN_EMAIL, call, make_user, save_key

pytestmark = pytest.mark.asyncio

ENTRY = {"provider": "gemini", "model": "gemini-flash-latest", "enabled": True}
ADMIN_ROUTES = (
    ("GET", "/admin/providers/order", None),
    ("PUT", "/admin/providers/order", {"entries": []}),
    ("POST", "/admin/providers/order/test", ENTRY),
    ("GET", "/admin/settings/llm", None),
    ("PUT", "/admin/settings/llm", {"free_onboarding_enabled": True}),
    ("PATCH", "/admin/users/00000000-0000-0000-0000-000000000000", {"is_paid": True}),
)


async def _admin():
    return await make_user(email=ADMIN_EMAIL)


async def test_admin_routes_reject_anonymous_and_non_admins(admin_env):
    user = await make_user()
    for method, path, body in ADMIN_ROUTES:
        anon = await call(method, path, json=body)
        assert anon.status_code == 401, (method, path)
        denied = await call(method, path, user, json=body)
        assert denied.status_code == 403, (method, path)


async def test_admin_mutations_need_the_csrf_echo(admin_env):
    admin = await _admin()
    for method, path, body in ADMIN_ROUTES:
        if method == "GET":
            continue
        response = await call(method, path, admin, versioned=True, json=body)
        assert response.status_code == 403, (method, path)


async def test_admin_order_defaults_and_options(admin_env):
    body = (await call("GET", "/admin/providers/order", await _admin())).json()
    assert body["entries"] == []
    assert body["embedding"] == {"provider": "gemini", "model": "text-embedding-004"}
    assert body["embedding_options"] == [
        {"provider": "gemini", "model": "text-embedding-004"},
        {"provider": "local", "model": "nomic-embed-text"},
    ]


async def test_admin_order_round_trip_and_embedding_change_starts_one_durable_reindex(
    admin_env,
):
    admin = await _admin()
    saved = await call("PUT", "/admin/providers/order", admin, json={"entries": [ENTRY]})
    assert saved.status_code == 200, saved.text
    assert saved.json()["entries"] == [ENTRY]
    assert saved.json()["reindex"]["status"] == "idle"  # embedding untouched: no reindex
    same = await call(
        "PUT",
        "/admin/providers/order",
        admin,
        json={
            "entries": [ENTRY],
            "embedding": {"provider": "gemini", "model": "text-embedding-004"},
        },
    )
    assert same.status_code == 200 and same.json()["reindex"]["status"] == "idle"
    local = {"provider": "local", "model": "nomic-embed-text"}
    changed = await call(
        "PUT",
        "/admin/providers/order",
        admin,
        json={"entries": [ENTRY], "embedding": local},
    )
    assert changed.status_code == 200
    assert changed.json()["embedding"] == local
    run = changed.json()["reindex"]
    assert (run["status"], run["target"]) == ("pending", "local/nomic-embed-text")
    # An identical re-save must not start a second run.
    again = await call(
        "PUT", "/admin/providers/order", admin, json={"entries": [ENTRY], "embedding": local}
    )
    assert again.json()["reindex"]["updated_at"] == run["updated_at"]
    # Saving only the order keeps the chosen embedding model and the run.
    kept = await call("PUT", "/admin/providers/order", admin, json={"entries": []})
    assert kept.json()["embedding"]["provider"] == "local"
    assert kept.json()["reindex"]["updated_at"] == run["updated_at"]


async def test_admin_can_trigger_and_read_the_reindex(admin_env):
    admin = await _admin()
    idle = (await call("GET", "/admin/providers/reindex", admin)).json()
    assert idle["status"] == "idle"
    first = (await call("POST", "/admin/providers/reindex", admin)).json()
    assert (first["status"], first["target"]) == ("pending", "gemini/text-embedding-004")
    assert (await call("GET", "/admin/providers/reindex", admin)).json()["status"] == "pending"
    user = await make_user()
    assert (await call("POST", "/admin/providers/reindex", user)).status_code == 403
    assert (await call("GET", "/admin/providers/reindex", user)).status_code == 403


@pytest.mark.parametrize(
    "body",
    [
        {"entries": [], "embedding": {"provider": "gemini", "model": "gemini-embedding-001"}},
        {"entries": [], "embedding": {"provider": "groq", "model": "text-embedding-004"}},
        {"entries": [ENTRY] * 11},
        {"entries": [{"provider": "nope", "model": "m"}]},
    ],
)
async def test_admin_order_validation(admin_env, body):
    response = await call("PUT", "/admin/providers/order", await _admin(), json=body)
    assert response.status_code == 422, response.text


async def test_free_onboarding_setting(admin_env):
    admin = await _admin()
    assert (await call("GET", "/admin/settings/llm", admin)).json() == {
        "free_onboarding_enabled": True
    }
    response = await call(
        "PUT", "/admin/settings/llm", admin, json={"free_onboarding_enabled": False}
    )
    assert response.json() == {"free_onboarding_enabled": False}
    assert await get_free_onboarding() is False
    bad = await call("PUT", "/admin/settings/llm", admin, json={"free_onboarding_enabled": "maybe"})
    assert bad.status_code == 422


async def test_patch_user_sets_paid_and_onboarding_access(admin_env):
    admin = await _admin()
    target = await make_user()
    response = await call(
        "PATCH",
        f"/admin/users/{target.id}",
        admin,
        json={"is_paid": True, "onboarding_access": "blocked"},
    )
    assert response.status_code == 200, response.text
    user = response.json()["user"]
    assert user["is_paid"] is True
    assert user["onboarding_access"] == "blocked"
    assert user["may_use_admin_keys"] is True
    assert user["is_admin"] is False
    # A partial update leaves the other field alone.
    partial = await call("PATCH", f"/admin/users/{target.id}", admin, json={"is_paid": False})
    user = partial.json()["user"]
    assert (user["is_paid"], user["onboarding_access"]) == (False, "blocked")
    assert user["onboarding_uses_admin_keys"] is False
    async with SessionFactory() as db:
        row = (await db.execute(select(User).where(User.id == target.id))).scalar_one()
    assert (row.is_paid, row.onboarding_access) == (False, "blocked")


async def test_patch_user_validation_and_admin_targets(admin_env):
    admin = await _admin()
    target = await make_user()
    bad = await call(
        "PATCH", f"/admin/users/{target.id}", admin, json={"onboarding_access": "maybe"}
    )
    assert bad.status_code == 422
    superuser = await call("PATCH", f"/admin/users/{admin.id}", admin, json={"is_paid": False})
    assert superuser.status_code == 422
    assert superuser.json()["code"] == "admin_not_restrictable"
    missing = await call(
        "PATCH", "/admin/users/00000000-0000-0000-0000-000000000000", admin, json={"is_paid": True}
    )
    assert missing.status_code == 404


async def test_user_detail_carries_the_access_state(admin_env):
    admin = await _admin()
    target = await make_user(paid=True)
    user = (await call("GET", f"/admin/users/{target.id}", admin)).json()["user"]
    assert user["is_paid"] is True and user["may_use_admin_keys"] is True


async def _stalled_track(user, published, monkeypatch):
    async def publish(track_id, user_id):
        published.append(str(track_id))
        return True

    monkeypatch.setattr("app.services.events.publish_track_authoring_job", publish)
    async with SessionFactory() as db:
        track = Track(user_id=user.id, track_type="topic", subject="DSA", brief_status="needs_key")
        db.add(track)
        await db.commit()
        await db.refresh(track)
    return track


async def test_admin_key_and_order_saves_resume_paid_users_only(admin_env, monkeypatch):
    admin = await _admin()
    paid = await make_user(paid=True)
    unpaid = await make_user()
    published: list[str] = []
    paid_track = await _stalled_track(paid, published, monkeypatch)
    await _stalled_track(unpaid, published, monkeypatch)
    # No admin order yet: saving the key alone resolves nothing.
    key = await call(
        "PUT", "/admin/providers/gemini", admin, json={"api_key": "AIzaSyAdminKeyForRequeue123456"}
    )
    assert key.status_code == 200, key.text
    assert published == []
    # The order makes the admin key usable for paid users: they resume, unpaid users do not.
    order = await call("PUT", "/admin/providers/order", admin, json={"entries": [ENTRY]})
    assert order.status_code == 200
    assert published == [str(paid_track.id)]


async def test_admin_key_save_resumes_paid_users_when_an_order_exists(admin_env, monkeypatch):
    admin = await _admin()
    paid = await make_user(paid=True)
    await save_order(None, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    published: list[str] = []
    track = await _stalled_track(paid, published, monkeypatch)
    response = await call(
        "PUT", "/admin/providers/gemini", admin, json={"api_key": "AIzaSyAdminKeyForRequeue123456"}
    )
    assert response.status_code == 200
    assert published == [str(track.id)]


async def test_marking_a_user_paid_resumes_their_jobs(monkeypatch):
    await save_key("gemini", "AIzaSyAdminKeyForPaid123456")
    await save_order(None, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    user = await make_user()
    published: list[str] = []
    track = await _stalled_track(user, published, monkeypatch)
    assert await set_paid(user.id, True) is True
    assert published == [str(track.id)]
    # Un-paying never queues anything.
    assert await set_paid(user.id, False) is True
    assert published == [str(track.id)]


async def test_free_onboarding_switch_requeues_without_error(admin_env):
    admin = await _admin()
    response = await call(
        "PUT", "/admin/settings/llm", admin, json={"free_onboarding_enabled": True}
    )
    assert response.status_code == 200


@pytest.mark.parametrize(
    "body",
    [{"is_paid": "yes"}, {"is_paid": 1}, {"is_paid": "false"}, {}, {"is_paid": None}],
)
async def test_patch_user_is_strict_and_rejects_an_empty_change(admin_env, body):
    admin = await _admin()
    target = await make_user()
    response = await call("PATCH", f"/admin/users/{target.id}", admin, json=body)
    assert response.status_code == 422, response.text
    async with SessionFactory() as db:
        row = (await db.execute(select(User).where(User.id == target.id))).scalar_one()
    assert row.is_paid is False


async def test_llm_settings_reject_non_boolean_values(admin_env):
    admin = await _admin()
    for value in ("false", "yes", 0, None):
        response = await call(
            "PUT", "/admin/settings/llm", admin, json={"free_onboarding_enabled": value}
        )
        assert response.status_code == 422, value
    assert await get_free_onboarding() is True


async def test_admin_users_list_carries_the_paid_flag(admin_env):
    admin = await _admin()
    paid = await make_user(paid=True)
    rows = (await call("GET", "/admin/users", admin)).json()
    by_id = {row["id"]: row for row in rows}
    assert by_id[str(paid.id)]["is_paid"] is True
    assert by_id[str(admin.id)]["is_paid"] is False
    assert by_id[str(paid.id)]["onboarding_access"] == "default"
