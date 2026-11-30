"""Isolation fixtures for provider-credential tests (test DB only)."""

import pytest
from sqlalchemy import delete

from app.db.sqlalchemy import SessionFactory
from app.models.provider_credential import ProviderCredentialRow


@pytest.fixture(autouse=True)
async def clean_provider_credentials(clean_users_table):
    """Remove credential rows after each test; users are cleaned by the root fixture."""
    yield
    async with SessionFactory() as db:
        await db.execute(delete(ProviderCredentialRow))
        await db.commit()
