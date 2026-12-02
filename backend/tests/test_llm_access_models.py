"""Schema for paid users, onboarding access, model orders and app settings."""

import uuid

import pytest
from sqlalchemy import delete, text
from sqlalchemy.exc import IntegrityError

from app.db.sqlalchemy import SessionFactory
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.user import User


@pytest.fixture(autouse=True)
async def _clean(clean_users_table):
    yield
    async with SessionFactory() as db:
        await db.execute(delete(LlmModelOrderRow))
        await db.execute(delete(AppSettingRow))
        await db.commit()


async def _make_user() -> User:
    async with SessionFactory() as db:
        user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"{uuid.uuid4()}@example.com")
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user


async def test_user_defaults():
    user = await _make_user()
    assert user.is_paid is False
    assert user.onboarding_access == "default"


async def test_one_admin_order_row():
    async with SessionFactory() as db:
        db.add(LlmModelOrderRow(user_id=None, entries=[]))
        await db.commit()
        db.add(LlmModelOrderRow(user_id=None, entries=[]))
        with pytest.raises(IntegrityError):
            await db.commit()


async def test_one_order_row_per_user_and_cascade():
    user = await _make_user()
    async with SessionFactory() as db:
        db.add(
            LlmModelOrderRow(
                user_id=user.id,
                entries=[{"provider": "groq", "model": "m", "enabled": True}],
                embedding={"provider": "gemini", "model": "text-embedding-004"},
            )
        )
        await db.commit()
        db.add(LlmModelOrderRow(user_id=user.id, entries=[]))
        with pytest.raises(IntegrityError):
            await db.commit()
        await db.rollback()
        await db.execute(delete(User).where(User.id == user.id))
        await db.commit()
        rows = (await db.execute(LlmModelOrderRow.__table__.select())).all()
        assert rows == []


async def test_app_setting_roundtrip():
    async with SessionFactory() as db:
        db.add(AppSettingRow(key="web_search", value={"enabled": True}))
        await db.commit()
        row = await db.get(AppSettingRow, "web_search")
        assert row is not None
        assert row.value == {"enabled": True}
        assert row.updated_at is not None


async def test_null_embedding_is_sql_null_not_json_null():
    async with SessionFactory() as db:
        db.add(LlmModelOrderRow(user_id=None, entries=[], embedding=None))
        await db.commit()
        is_sql_null = (
            await db.execute(
                text("SELECT embedding IS NULL FROM llm_model_orders WHERE user_id IS NULL")
            )
        ).scalar_one()
        assert is_sql_null is True
