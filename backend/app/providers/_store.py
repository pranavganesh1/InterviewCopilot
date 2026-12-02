"""Postgres CRUD for global and per-user provider credentials (I/O)."""

import uuid

import structlog
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.provider_credential import ProviderCredentialRow

from ._crypto import decrypt_credential, encrypt_credential, key_hint
from .contracts import CredentialMaterial, MaskedCredential, ProviderCredential, ProviderId

log = structlog.get_logger(module="providers")


def _to_masked(row: ProviderCredentialRow) -> MaskedCredential:
    return MaskedCredential(
        provider=ProviderId(row.provider),
        key_hint=row.key_hint,
        base_url=row.base_url,
        model_alias=row.model_alias,
        enabled=row.enabled,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _scope(user_id: uuid.UUID | None) -> str:
    return "global" if user_id is None else "user"


async def upsert_credential(
    db: AsyncSession,
    *,
    credential: ProviderCredential,
    user_id: uuid.UUID | None = None,
) -> MaskedCredential:
    """Insert or replace one credential. ``user_id=None`` means the global row."""
    provider = credential.provider.value
    # Only the ``local`` provider may omit the key (validated by the contract).
    ciphertext = encrypt_credential(credential.api_key) if credential.api_key else None
    hint = key_hint(credential.api_key) if credential.api_key else ""
    row = (
        await db.execute(
            select(ProviderCredentialRow).where(
                ProviderCredentialRow.user_id == user_id,
                ProviderCredentialRow.provider == provider,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        row = ProviderCredentialRow(
            user_id=user_id,
            provider=provider,
            encrypted_key=ciphertext,
            key_hint=hint,
            base_url=credential.base_url,
            model_alias=credential.model_alias,
            enabled=credential.enabled,
        )
        db.add(row)
    else:
        row.encrypted_key = ciphertext
        row.key_hint = hint
        row.base_url = credential.base_url
        row.model_alias = credential.model_alias
        row.enabled = credential.enabled
    await db.commit()
    await db.refresh(row)
    log.info("credential_upserted", provider=provider, scope=_scope(user_id), outcome="ok")
    return _to_masked(row)


async def get_credential(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId
) -> MaskedCredential | None:
    """Return the masked credential for an exact (scope, provider) pair."""
    row = (
        await db.execute(
            select(ProviderCredentialRow).where(
                ProviderCredentialRow.user_id == user_id,
                ProviderCredentialRow.provider == provider.value,
            )
        )
    ).scalar_one_or_none()
    return _to_masked(row) if row is not None else None


async def list_credentials(
    db: AsyncSession, *, user_id: uuid.UUID | None
) -> list[MaskedCredential]:
    """List global rows (``user_id=None``) or one user's rows, masked."""
    rows = (
        (
            await db.execute(
                select(ProviderCredentialRow)
                .where(ProviderCredentialRow.user_id == user_id)
                .order_by(ProviderCredentialRow.provider)
            )
        )
        .scalars()
        .all()
    )
    return [_to_masked(row) for row in rows]


async def delete_credential(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId
) -> bool:
    """Delete one credential; return whether a row existed."""
    row = (
        await db.execute(
            select(ProviderCredentialRow).where(
                ProviderCredentialRow.user_id == user_id,
                ProviderCredentialRow.provider == provider.value,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        log.info(
            "credential_delete_skipped",
            provider=provider.value,
            scope=_scope(user_id),
            outcome="not_found",
        )
        return False
    await db.delete(row)
    await db.commit()
    log.info("credential_deleted", provider=provider.value, scope=_scope(user_id), outcome="ok")
    return True


async def _load_row(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId | str
) -> ProviderCredentialRow | None:
    return (
        await db.execute(
            select(ProviderCredentialRow).where(
                ProviderCredentialRow.user_id == user_id,
                ProviderCredentialRow.provider == ProviderId(provider).value,
            )
        )
    ).scalar_one_or_none()


async def load_secret(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId | str
) -> str | None:
    """Decrypted key for internal resolution only. Never log or return via an API.

    ``None`` when no row exists or the row has no key (the ``local`` provider).
    """
    row = await _load_row(db, user_id=user_id, provider=provider)
    if row is None or row.encrypted_key is None:
        return None
    return decrypt_credential(row.encrypted_key)


async def load_base_url(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId | str
) -> str | None:
    """Stored base URL for an exact (scope, provider) pair, or ``None``."""
    row = await _load_row(db, user_id=user_id, provider=provider)
    return row.base_url if row is not None else None


async def load_materials(
    db: AsyncSession, *, user_ids: list[uuid.UUID | None]
) -> list[CredentialMaterial]:
    """Decrypted credentials of several scopes in ONE query (``None`` = the global scope).

    Internal resolution only. Disabled rows are returned with ``enabled=False`` so the
    caller decides; plaintext never leaves the process.
    """
    scopes = {uid for uid in user_ids if uid is not None}
    include_global = any(uid is None for uid in user_ids)
    conditions = []
    if scopes:
        conditions.append(ProviderCredentialRow.user_id.in_(scopes))
    if include_global:
        conditions.append(ProviderCredentialRow.user_id.is_(None))
    if not conditions:
        return []
    rows = (await db.execute(select(ProviderCredentialRow).where(or_(*conditions)))).scalars().all()
    return [
        CredentialMaterial(
            user_id=row.user_id,
            provider=ProviderId(row.provider),
            api_key=decrypt_credential(row.encrypted_key) if row.encrypted_key else None,
            base_url=row.base_url,
            enabled=row.enabled,
        )
        for row in rows
    ]
