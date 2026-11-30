"""Adapter surface requested by the provider API routes (thin wrappers over the store)."""

import uuid

from app.db.sqlalchemy import SessionFactory
from app.models.user import User
from app.providers import (
    KEY_PREFIXES,
    PROVIDER_IDS,
    delete_for_user,
    delete_global,
    get_for_user,
    get_global,
    list_for_user,
    list_global,
    upsert_for_user,
    upsert_global,
)


async def _make_user(email: str) -> uuid.UUID:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{email}", email=email, name="Adapter Test")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


def test_public_id_and_prefix_constants():
    assert frozenset({"groq", "gemini", "openrouter", "nim"}) == PROVIDER_IDS
    assert KEY_PREFIXES["groq"] == "gsk_"
    assert KEY_PREFIXES["gemini"] == "AIza"
    assert KEY_PREFIXES["openrouter"] == "sk-or-v1-"
    assert KEY_PREFIXES["nim"] == "nvapi-"


async def test_global_wrappers_accept_string_provider_and_api_key():
    async with SessionFactory() as db:
        masked = await upsert_global(db, provider="groq", api_key="gsk_1234567890abcd")
        assert masked.provider.value == "groq"
        assert masked.key_hint == "abcd"
        assert (await get_global(db, "groq")).key_hint == "abcd"
        assert [r.key_hint for r in await list_global(db)] == ["abcd"]
    async with SessionFactory() as db:
        assert await delete_global(db, "groq") is True
        assert await delete_global(db, "groq") is False
        assert await list_global(db) == []


async def test_user_wrappers_accept_string_user_id():
    user_id = await _make_user("adapter@example.com")
    other_id = await _make_user("adapter-other@example.com")
    async with SessionFactory() as db:
        masked = await upsert_for_user(
            db,
            user_id=str(user_id),
            provider="gemini",
            api_key="AIza1234wxyz",
            model_alias="gemini/custom",
            enabled=False,
        )
        assert masked.key_hint == "wxyz"
        assert masked.enabled is False
        assert (await get_for_user(db, str(user_id), "gemini")).model_alias == "gemini/custom"
        assert len(await list_for_user(db, str(user_id))) == 1
        assert await list_for_user(db, str(other_id)) == []
    async with SessionFactory() as db:
        assert await delete_for_user(db, str(user_id), "gemini") is True
        assert await delete_for_user(db, str(user_id), "gemini") is False


async def test_wrappers_reject_unknown_provider():
    async with SessionFactory() as db:
        try:
            await upsert_global(db, provider="nvidia", api_key="nvapi_1234abcd")
        except ValueError:
            pass
        else:
            raise AssertionError("unknown provider must raise ValueError")
