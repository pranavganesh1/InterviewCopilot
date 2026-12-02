"""Isolation for llm_access DB tests."""

import pytest
from sqlalchemy import delete

from app.db.sqlalchemy import SessionFactory
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.provider_credential import ProviderCredentialRow


@pytest.fixture(autouse=True)
async def clean_llm_access(clean_users_table):
    yield
    async with SessionFactory() as db:
        await db.execute(delete(LlmModelOrderRow))
        await db.execute(delete(AppSettingRow))
        await db.execute(delete(ProviderCredentialRow))
        await db.commit()
