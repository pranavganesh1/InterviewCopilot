"""Store tests: global/user isolation, upsert, delete, cascade, constraints, masking."""

import uuid

import pytest
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.db.sqlalchemy import SessionFactory
from app.models.provider_credential import ProviderCredentialRow
from app.models.user import User
from app.providers import (
    CredentialSource,
    MaskedCredential,
    ProviderCredential,
    ProviderId,
    delete_credential,
    get_credential,
    get_effective_credential,
    get_global_credential,
    get_user_credential,
    list_credentials,
    load_secret,
    upsert_credential,
)


def _credential(provider: ProviderId | str, key: str, **overrides) -> ProviderCredential:
    values = {"provider": provider, "api_key": key}
    values.update(overrides)
    return ProviderCredential(**values)


async def _make_user(email: str) -> uuid.UUID:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{email}", email=email, name="Provider Test")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user.id


async def test_upsert_global_and_list():
    async with SessionFactory() as db:
        masked = await upsert_credential(
            db,
            credential=_credential(ProviderId.GROQ, "gsk_1234567890abcd", model_alias="groq/alias"),
        )
    assert masked.provider == ProviderId.GROQ
    assert masked.key_hint == "abcd"
    assert masked.model_alias == "groq/alias"
    assert masked.enabled is True

    async with SessionFactory() as db:
        rows = await list_credentials(db, user_id=None)
    assert rows == [masked]


async def test_global_and_user_rows_are_isolated():
    user_id = await _make_user("iso@example.com")
    async with SessionFactory() as db:
        await upsert_credential(db, credential=_credential(ProviderId.GROQ, "gsk_global1234"))
        await upsert_credential(
            db, user_id=user_id, credential=_credential(ProviderId.GROQ, "gsk_user5678wxyz")
        )

    async with SessionFactory() as db:
        global_rows = await list_credentials(db, user_id=None)
        user_rows = await list_credentials(db, user_id=user_id)
        assert [r.key_hint for r in global_rows] == ["1234"]
        assert [r.key_hint for r in user_rows] == ["wxyz"]
        assert (await get_credential(db, user_id=None, provider=ProviderId.GROQ)).key_hint == "1234"
        assert (
            await get_credential(db, user_id=user_id, provider=ProviderId.GROQ)
        ).key_hint == "wxyz"
        assert await load_secret(db, user_id=None, provider=ProviderId.GROQ) == "gsk_global1234"
        assert (
            await load_secret(db, user_id=user_id, provider=ProviderId.GROQ) == "gsk_user5678wxyz"
        )


async def test_two_users_with_same_provider_are_isolated():
    first = await _make_user("first@example.com")
    second = await _make_user("second@example.com")
    async with SessionFactory() as db:
        await upsert_credential(db, user_id=first, credential=_credential("gemini", "AIza1111aaaa"))
        await upsert_credential(
            db, user_id=second, credential=_credential("gemini", "AIza2222bbbb")
        )

    async with SessionFactory() as db:
        assert (
            await get_credential(db, user_id=first, provider=ProviderId.GEMINI)
        ).key_hint == "aaaa"
        assert (
            await get_credential(db, user_id=second, provider=ProviderId.GEMINI)
        ).key_hint == "bbbb"
        assert await list_credentials(db, user_id=None) == []


async def test_upsert_replaces_existing_row():
    async with SessionFactory() as db:
        first = await upsert_credential(
            db, credential=_credential("nim", "nvapi_1234aaaa", model_alias="old", enabled=True)
        )
        original_id = (await db.execute(select(ProviderCredentialRow))).scalar_one().id
        second = await upsert_credential(
            db, credential=_credential("nim", "nvapi_5678bbbb", model_alias="new", enabled=False)
        )
        rows = (await db.execute(select(ProviderCredentialRow))).scalars().all()
    assert len(rows) == 1
    assert first.key_hint == "aaaa"
    assert second.key_hint == "bbbb"
    assert second.model_alias == "new"
    assert second.enabled is False
    assert rows[0].id == original_id  # upsert updates in place, no duplicate row


async def test_missing_credential_returns_none():
    user_id = await _make_user("missing@example.com")
    async with SessionFactory() as db:
        assert await get_credential(db, user_id=None, provider=ProviderId.NIM) is None
        assert await get_credential(db, user_id=user_id, provider=ProviderId.NIM) is None
        assert await load_secret(db, user_id=user_id, provider=ProviderId.NIM) is None
        assert await delete_credential(db, user_id=user_id, provider=ProviderId.NIM) is False


async def test_delete_only_removes_matching_scope():
    user_id = await _make_user("delete@example.com")
    async with SessionFactory() as db:
        await upsert_credential(db, credential=_credential("groq", "gsk_global1234"))
        await upsert_credential(
            db, user_id=user_id, credential=_credential("groq", "gsk_user5678wxyz")
        )

    async with SessionFactory() as db:
        assert await delete_credential(db, user_id=user_id, provider=ProviderId.GROQ) is True
        assert await delete_credential(db, user_id=user_id, provider=ProviderId.GROQ) is False
        assert await get_credential(db, user_id=None, provider=ProviderId.GROQ) is not None
        assert await list_credentials(db, user_id=user_id) == []


async def test_user_delete_cascades_to_credential():
    user_id = await _make_user("cascade@example.com")
    async with SessionFactory() as db:
        await upsert_credential(
            db, user_id=user_id, credential=_credential("gemini", "AIza9999zzzz")
        )

    async with SessionFactory() as db:
        await db.execute(delete(User).where(User.id == user_id))
        await db.commit()

    async with SessionFactory() as db:
        remaining = (
            (
                await db.execute(
                    select(ProviderCredentialRow).where(ProviderCredentialRow.user_id == user_id)
                )
            )
            .scalars()
            .all()
        )
        assert remaining == []


async def test_global_rows_are_unique_per_provider():
    async with SessionFactory() as db:
        db.add(
            ProviderCredentialRow(
                user_id=None,
                provider=ProviderId.OPENROUTER.value,
                encrypted_key=b"v1:cipher",
                key_hint="aaaa",
            )
        )
        await db.commit()
    async with SessionFactory() as db:
        db.add(
            ProviderCredentialRow(
                user_id=None,
                provider=ProviderId.OPENROUTER.value,
                encrypted_key=b"v1:cipher2",
                key_hint="bbbb",
            )
        )
        with pytest.raises(IntegrityError):
            await db.commit()
        await db.rollback()


async def test_user_provider_pairs_are_unique():
    user_id = await _make_user("unique@example.com")
    async with SessionFactory() as db:
        db.add(
            ProviderCredentialRow(
                user_id=user_id,
                provider=ProviderId.GROQ.value,
                encrypted_key=b"v1:cipher",
                key_hint="aaaa",
            )
        )
        await db.commit()
    async with SessionFactory() as db:
        db.add(
            ProviderCredentialRow(
                user_id=user_id,
                provider=ProviderId.GROQ.value,
                encrypted_key=b"v1:cipher2",
                key_hint="bbbb",
            )
        )
        with pytest.raises(IntegrityError):
            await db.commit()
        await db.rollback()


async def test_secret_is_encrypted_at_rest():
    async with SessionFactory() as db:
        await upsert_credential(
            db, credential=_credential("openrouter", "sk-or-v1-SUPERSECRETabcd")
        )
        row = (await db.execute(select(ProviderCredentialRow))).scalar_one()
        assert row.encrypted_key.startswith(b"v1:")
        assert b"SUPERSECRET" not in row.encrypted_key


def test_masked_contract_has_no_secret_fields():
    assert set(MaskedCredential.model_fields) == {
        "provider",
        "key_hint",
        "model_alias",
        "enabled",
        "created_at",
        "updated_at",
    }


async def test_effective_credential_prefers_user_then_global():
    user_id = await _make_user("effective@example.com")
    async with SessionFactory() as db:
        await upsert_credential(db, credential=_credential("groq", "gsk_global1234"))
        await upsert_credential(
            db,
            user_id=user_id,
            credential=_credential("groq", "gsk_user5678wxyz", model_alias="groq/own"),
        )

    resolved = await get_effective_credential("groq", user_id)
    assert resolved is not None
    assert resolved.provider == ProviderId.GROQ
    assert resolved.api_key == "gsk_user5678wxyz"
    assert resolved.model_alias == "groq/own"
    assert resolved.source == CredentialSource.USER
    assert resolved.source == "user"  # StrEnum remains string-comparable
    assert resolved.enabled is True

    global_only = await get_effective_credential(ProviderId.GROQ, None)
    assert global_only is not None
    assert global_only.api_key == "gsk_global1234"
    assert global_only.source == CredentialSource.GLOBAL


async def test_effective_credential_skips_disabled_user_row():
    user_id = await _make_user("disabled@example.com")
    async with SessionFactory() as db:
        await upsert_credential(db, credential=_credential("nim", "nvapi_global1234"))
        await upsert_credential(
            db, user_id=user_id, credential=_credential("nim", "nvapi_disabled5678", enabled=False)
        )

    resolved = await get_effective_credential("nim", user_id)
    assert resolved is not None
    assert resolved.api_key == "nvapi_global1234"
    assert resolved.source == CredentialSource.GLOBAL


async def test_effective_credential_returns_none_when_absent_or_all_disabled():
    user_id = await _make_user("none@example.com")
    assert await get_effective_credential("openrouter", user_id) is None
    assert await get_effective_credential("openrouter", None) is None

    async with SessionFactory() as db:
        await upsert_credential(
            db, credential=_credential("openrouter", "sk-or-v1-disabledabcd", enabled=False)
        )
    assert await get_effective_credential("openrouter", None) is None


async def test_scoped_reads_expose_disabled_rows_for_fallthrough_logging():
    user_id = await _make_user("scoped@example.com")
    async with SessionFactory() as db:
        await upsert_credential(
            db,
            user_id=user_id,
            credential=_credential(
                "groq", "gsk_disabled1234", model_alias="groq/own", enabled=False
            ),
        )
        await upsert_credential(
            db, credential=_credential("groq", "gsk_global5678wxyz", enabled=True)
        )

    user_row = await get_user_credential("groq", user_id)
    assert user_row is not None
    assert user_row.enabled is False
    assert user_row.api_key == "gsk_disabled1234"
    assert user_row.model_alias == "groq/own"
    assert user_row.source == CredentialSource.USER

    global_row = await get_global_credential("groq")
    assert global_row is not None
    assert global_row.enabled is True
    assert global_row.api_key == "gsk_global5678wxyz"
    assert global_row.source == CredentialSource.GLOBAL

    assert await get_user_credential("gemini", user_id) is None
    assert await get_global_credential("gemini") is None
