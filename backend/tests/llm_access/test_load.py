"""DB-backed resolution against the test database."""

import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.llm_access import (
    SYSTEM,
    EmbeddingChoice,
    LlmNotConfigured,
    OrderEntry,
    OwnerRequired,
    get_access,
    get_app_setting,
    load_embedding_choice,
    load_order,
    resolve_chain,
    resolve_embedding,
    save_order,
    set_app_setting,
    set_onboarding_access,
    set_paid,
)
from app.models.user import User
from app.providers import ProviderCredential, upsert_credential


async def _user(
    *, paid: bool = False, onboarding_access: str = "default", email: str | None = None
):
    async with SessionFactory() as db:
        user = User(
            google_sub=f"sub-{uuid.uuid4()}",
            email=email or f"{uuid.uuid4()}@example.com",
            is_paid=paid,
            onboarding_access=onboarding_access,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


async def _key(provider: str, key: str, user_id=None, **extra):
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            credential=ProviderCredential(provider=provider, api_key=key, **extra),
            user_id=user_id,
        )


GEMINI_KEY = "AIzaSyTestKey1234567890"


async def test_unpaid_user_with_own_key_resolves_it():
    uid = await _user()
    await _key("gemini", GEMINI_KEY, uid)
    await save_order(uid, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    chain = await resolve_chain(uid)
    assert len(chain) == 1
    assert chain[0].api_key == GEMINI_KEY
    assert chain[0].litellm_model == "gemini/gemini-flash-latest"
    assert chain[0].source == "user"


async def test_no_keys_raises_typed_error_with_user_message():
    uid = await _user()
    with pytest.raises(LlmNotConfigured) as exc:
        await resolve_chain(uid)
    assert exc.value.code == "llm_not_configured"
    assert exc.value.status_code == 409
    assert "Profile" in exc.value.message


async def test_paid_user_without_order_uses_admin_order_and_keys():
    uid = await _user(paid=True)
    await _key("groq", "gsk_adminkey123456")
    await save_order(None, [OrderEntry(provider="groq", model="openai/gpt-oss-120b")])
    chain = await resolve_chain(uid)
    assert [(e.provider, e.source) for e in chain] == [("groq", "admin")]
    assert chain[0].api_key == "gsk_adminkey123456"


async def test_admin_email_gets_admin_keys_and_admin_error_message():
    email = "boss@example.com"
    settings = get_settings()
    original = settings.admin_emails
    settings.admin_emails = email
    try:
        uid = await _user(email=email)
        with pytest.raises(LlmNotConfigured) as exc:
            await resolve_chain(uid)
        assert "Admin" in exc.value.message
        await _key("groq", "gsk_adminkey123456")
        await save_order(None, [OrderEntry(provider="groq", model="m")])
        assert [e.source for e in await resolve_chain(uid)] == ["admin"]
        assert (await get_access(uid)).is_admin is True
    finally:
        settings.admin_emails = original


async def test_system_call_uses_admin():
    await _key("groq", "gsk_adminkey123456")
    await save_order(None, [OrderEntry(provider="groq", model="m")])
    assert [e.source for e in await resolve_chain(SYSTEM)] == ["admin"]


async def test_free_onboarding_setting_gates_unpaid_onboarding():
    uid = await _user()
    await _key("groq", "gsk_adminkey123456")
    await save_order(None, [OrderEntry(provider="groq", model="m")])
    assert [e.source for e in await resolve_chain(uid, purpose="onboarding")] == ["admin"]
    with pytest.raises(LlmNotConfigured):
        await resolve_chain(uid, purpose="default")
    await set_app_setting("free_onboarding_enabled", False)
    with pytest.raises(LlmNotConfigured):
        await resolve_chain(uid, purpose="onboarding")
    allowed = await _user(onboarding_access="allowed")
    assert [e.source for e in await resolve_chain(allowed, purpose="onboarding")] == ["admin"]


async def test_disabled_credential_is_ignored():
    uid = await _user()
    await _key("gemini", GEMINI_KEY, uid, enabled=False)
    await save_order(uid, [OrderEntry(provider="gemini", model="m")])
    with pytest.raises(LlmNotConfigured):
        await resolve_chain(uid)


async def test_keyless_local_provider_resolves_with_base_url():
    async with SessionFactory() as db:  # the admin's global local server
        await upsert_credential(
            db,
            credential=ProviderCredential(provider="local", base_url="http://h:11434/v1"),
            user_id=None,
        )
    await save_order(None, [OrderEntry(provider="local", model="llama3.1:8b")])
    chain = await resolve_chain(SYSTEM)
    assert chain[0].litellm_model == "openai/llama3.1:8b"
    assert chain[0].api_base == "http://h:11434/v1"
    assert chain[0].api_key is None


async def test_resolve_embedding():
    unpaid = await _user()
    assert await resolve_embedding(unpaid) is None
    await _key("gemini", GEMINI_KEY, unpaid)
    own = await resolve_embedding(unpaid)
    assert own is not None
    assert (own.api_key, own.litellm_model, own.source) == (
        GEMINI_KEY,
        "gemini/text-embedding-004",
        "user",
    )
    paid = await _user(paid=True)
    assert await resolve_embedding(paid) is None
    await _key("gemini", "AIzaAdminKey123456")
    via_admin = await resolve_embedding(paid)
    assert via_admin is not None and via_admin.source == "admin"
    assert (await resolve_embedding(SYSTEM)) is not None


async def test_embedding_choice_defaults_and_save_keeps_it_on_none():
    default = await load_embedding_choice()
    assert (default.provider.value, default.model) == ("gemini", "text-embedding-004")
    choice = EmbeddingChoice(provider="local", model="nomic-embed-text")
    await save_order(None, [], embedding=choice)
    await save_order(None, [OrderEntry(provider="groq", model="m")])  # embedding untouched
    assert (await load_embedding_choice()) == choice
    assert [e.model for e in await load_order(None)] == ["m"]


async def test_embedding_only_on_admin_order():
    uid = await _user()
    with pytest.raises(ValueError):
        await save_order(uid, [], embedding=EmbeddingChoice(provider="gemini", model="m"))


async def test_app_settings_roundtrip():
    assert await get_app_setting("x", "dflt") == "dflt"
    await set_app_setting("x", True)
    assert await get_app_setting("x", False) is True
    await set_app_setting("x", {"a": 1})
    assert await get_app_setting("x") == {"a": 1}


async def test_get_access_reports_decided_flags():
    uid = await _user(onboarding_access="blocked")
    access = await get_access(uid)
    assert access.may_use_admin_keys is False
    assert access.onboarding_uses_admin_keys is False
    paid = await get_access(await _user(paid=True))
    assert paid.may_use_admin_keys is True


async def test_set_onboarding_access_validates():
    uid = await _user()
    assert await set_onboarding_access(uid, "blocked") is True
    assert (await get_access(uid)).onboarding_access == "blocked"
    with pytest.raises(ValueError):
        await set_onboarding_access(uid, "sometimes")  # type: ignore[arg-type]
    assert await set_onboarding_access(uuid.uuid4(), "allowed") is False


async def test_db_rejects_invalid_onboarding_access():
    async with SessionFactory() as db:
        db.add(User(google_sub="s-bad", email="bad@example.com", onboarding_access="sometimes"))
        with pytest.raises(IntegrityError):
            await db.commit()


async def test_set_paid_flips_capability():
    uid = await _user()
    assert (await get_access(uid)).may_use_admin_keys is False
    assert await set_paid(uid, True) is True
    assert (await get_access(uid)).may_use_admin_keys is True


async def test_int_and_bool_settings_roundtrip():
    await set_app_setting("n", 5)
    await set_app_setting("b", False)
    assert await get_app_setting("n") == 5
    assert await get_app_setting("b", True) is False


async def test_blocked_user_with_own_key_and_no_order_resolves_like_unblocked():
    await _key("gemini", "AIzaAdminKey123456")
    await save_order(None, [OrderEntry(provider="gemini", model="gemini-flash-latest")])
    sources = []
    for access in ("default", "blocked"):
        uid = await _user(onboarding_access=access)
        await _key("gemini", GEMINI_KEY, uid)
        chain = await resolve_chain(uid, purpose="onboarding")
        sources.append([(e.source, e.api_key) for e in chain])
    assert sources == [[("user", GEMINI_KEY)], [("user", GEMINI_KEY)]]


@pytest.mark.parametrize("stored", ["false", 0, None, "no", {"enabled": False}])
async def test_free_onboarding_ignores_non_boolean_stored_values(stored):
    uid = await _user()
    await _key("groq", "gsk_adminkey123456")
    await save_order(None, [OrderEntry(provider="groq", model="m")])
    await set_app_setting("free_onboarding_enabled", stored)
    # Not a bool: the default (on) applies, so unpaid onboarding still uses admin keys.
    assert [e.source for e in await resolve_chain(uid, purpose="onboarding")] == ["admin"]


async def test_resolve_chain_query_count_is_bounded():
    from sqlalchemy import event

    from app.db.sqlalchemy import engine

    uid = await _user()
    for provider, key in (("gemini", GEMINI_KEY), ("groq", "gsk_ownkey123456"), ("nim", "nvapi-k")):
        await _key(provider, key, uid)
        await _key(provider, key + "-admin")
    await save_order(None, [OrderEntry(provider="gemini", model="m")])
    statements: list[str] = []

    def count(conn, cursor, statement, *args):
        statements.append(statement)

    event.listen(engine.sync_engine, "before_cursor_execute", count)
    try:
        await resolve_chain(uid)
        user_queries = len(statements)
        statements.clear()
        await resolve_chain(SYSTEM)
        system_queries = len(statements)
        statements.clear()
        await resolve_embedding(uid)
        embedding_queries = len(statements)
    finally:
        event.remove(engine.sync_engine, "before_cursor_execute", count)
    # user + setting + orders + credentials; a system call has no user lookup.
    assert user_queries <= 4
    assert system_queries <= 3
    assert embedding_queries <= 4


def test_downgrade_does_not_depend_on_the_check_constraint_existing():
    """DBs migrated before the constraint was added must still downgrade."""
    import importlib.util
    import inspect
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "alembic/versions/a1c2e3f4b5d6_llm_access.py"
    spec = importlib.util.spec_from_file_location("llm_access_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert "drop_constraint" not in inspect.getsource(module.downgrade)


async def test_resolution_without_an_owner_fails_loudly():
    with pytest.raises(OwnerRequired):
        await resolve_chain(None)  # type: ignore[arg-type]
    with pytest.raises(OwnerRequired):
        await resolve_embedding(None)  # type: ignore[arg-type]
    with pytest.raises(OwnerRequired):
        await get_access(None)  # type: ignore[arg-type]
