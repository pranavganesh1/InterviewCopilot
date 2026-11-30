"""Postgres CRUD for global and per-user provider credentials (I/O)."""

import uuid

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.sqlalchemy import SessionFactory
from app.models.provider_credential import ProviderCredentialRow

from ._crypto import decrypt_credential, encrypt_credential, key_hint
from .contracts import (
    CredentialSource,
    MaskedCredential,
    ProviderCredential,
    ProviderId,
    ResolvedCredential,
)

log = structlog.get_logger(module="providers")


def _to_masked(row: ProviderCredentialRow) -> MaskedCredential:
    return MaskedCredential(
        provider=ProviderId(row.provider),
        key_hint=row.key_hint,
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
    ciphertext = encrypt_credential(credential.api_key)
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
            key_hint=key_hint(credential.api_key),
            model_alias=credential.model_alias,
            enabled=credential.enabled,
        )
        db.add(row)
    else:
        row.encrypted_key = ciphertext
        row.key_hint = key_hint(credential.api_key)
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


async def load_secret(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId
) -> str | None:
    """Decrypted key for internal resolution only. Never log or return via an API."""
    row = (
        await db.execute(
            select(ProviderCredentialRow).where(
                ProviderCredentialRow.user_id == user_id,
                ProviderCredentialRow.provider == provider.value,
            )
        )
    ).scalar_one_or_none()
    if row is None:
        return None
    return decrypt_credential(row.encrypted_key)


async def get_effective_credential(
    provider: ProviderId | str,
    user_id: uuid.UUID | None,
    db: AsyncSession | None = None,
) -> ResolvedCredential | None:
    """DB-only precedence: enabled user row, else enabled global row, else None.

    Environment fallback belongs to the caller (gateway). Pass ``db`` to reuse an
    existing session; when omitted, a short-lived session is opened here.
    """
    pid = ProviderId(provider)
    scopes = (
        ((user_id, CredentialSource.USER), (None, CredentialSource.GLOBAL))
        if user_id is not None
        else ((None, CredentialSource.GLOBAL),)
    )

    async def _lookup(session: AsyncSession) -> ResolvedCredential | None:
        for scope_id, source in scopes:
            masked = await get_credential(session, user_id=scope_id, provider=pid)
            if masked is None or not masked.enabled:
                continue
            api_key = await load_secret(session, user_id=scope_id, provider=pid)
            if api_key is None:
                continue
            log.info(
                "credential_resolved",
                provider=pid.value,
                scope=source.value,
                outcome="ok",
            )
            return ResolvedCredential(
                provider=pid,
                api_key=api_key,
                model_alias=masked.model_alias,
                source=source,
                enabled=masked.enabled,
            )
        log.info("credential_resolved", provider=pid.value, outcome="not_found")
        return None

    if db is not None:
        return await _lookup(db)
    async with SessionFactory() as session:
        return await _lookup(session)


# --- Thin adapters for the API routes ---------------------------------------
# Same storage semantics, but accept string provider/user ids and a raw api_key
# so callers do not have to construct Pydantic objects themselves.


def _as_user_id(user_id: uuid.UUID | str) -> uuid.UUID:
    return user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(str(user_id))


def _as_provider(provider: ProviderId | str) -> ProviderId:
    return ProviderId(provider)


async def list_global(db: AsyncSession) -> list[MaskedCredential]:
    return await list_credentials(db, user_id=None)


async def get_global(db: AsyncSession, provider: ProviderId | str) -> MaskedCredential | None:
    return await get_credential(db, user_id=None, provider=_as_provider(provider))


async def upsert_global(
    db: AsyncSession,
    *,
    provider: ProviderId | str,
    api_key: str,
    model_alias: str | None = None,
    enabled: bool = True,
) -> MaskedCredential:
    return await upsert_credential(
        db,
        user_id=None,
        credential=ProviderCredential(
            provider=_as_provider(provider),
            api_key=api_key,
            model_alias=model_alias,
            enabled=enabled,
        ),
    )


async def delete_global(db: AsyncSession, provider: ProviderId | str) -> bool:
    return await delete_credential(db, user_id=None, provider=_as_provider(provider))


async def list_for_user(db: AsyncSession, user_id: uuid.UUID | str) -> list[MaskedCredential]:
    return await list_credentials(db, user_id=_as_user_id(user_id))


async def get_for_user(
    db: AsyncSession, user_id: uuid.UUID | str, provider: ProviderId | str
) -> MaskedCredential | None:
    return await get_credential(db, user_id=_as_user_id(user_id), provider=_as_provider(provider))


async def upsert_for_user(
    db: AsyncSession,
    *,
    user_id: uuid.UUID | str,
    provider: ProviderId | str,
    api_key: str,
    model_alias: str | None = None,
    enabled: bool = True,
) -> MaskedCredential:
    return await upsert_credential(
        db,
        user_id=_as_user_id(user_id),
        credential=ProviderCredential(
            provider=_as_provider(provider),
            api_key=api_key,
            model_alias=model_alias,
            enabled=enabled,
        ),
    )


async def delete_for_user(
    db: AsyncSession, user_id: uuid.UUID | str, provider: ProviderId | str
) -> bool:
    return await delete_credential(
        db, user_id=_as_user_id(user_id), provider=_as_provider(provider)
    )


# --- Scoped reads for resolution/fallback logging ---------------------------
# Unlike get_effective_credential, these return disabled rows too (with
# enabled=False) so callers can log a fallthrough reason. Plaintext api_key is
# for in-memory use only — never log the returned object.


async def _scoped_resolved(
    db: AsyncSession, *, user_id: uuid.UUID | None, provider: ProviderId, source: CredentialSource
) -> ResolvedCredential | None:
    masked = await get_credential(db, user_id=user_id, provider=provider)
    if masked is None:
        return None
    api_key = await load_secret(db, user_id=user_id, provider=provider)
    if api_key is None:
        return None
    return ResolvedCredential(
        provider=provider,
        api_key=api_key,
        model_alias=masked.model_alias,
        source=source,
        enabled=masked.enabled,
    )


async def get_user_credential(
    provider: ProviderId | str,
    user_id: uuid.UUID | str,
    db: AsyncSession | None = None,
) -> ResolvedCredential | None:
    """One user's row (even if disabled), or None. Optional session reuse."""
    pid, uid = _as_provider(provider), _as_user_id(user_id)
    if db is not None:
        return await _scoped_resolved(db, user_id=uid, provider=pid, source=CredentialSource.USER)
    async with SessionFactory() as session:
        return await _scoped_resolved(
            session, user_id=uid, provider=pid, source=CredentialSource.USER
        )


async def get_global_credential(
    provider: ProviderId | str, db: AsyncSession | None = None
) -> ResolvedCredential | None:
    """The global row (even if disabled), or None. Optional session reuse."""
    pid = _as_provider(provider)
    if db is not None:
        return await _scoped_resolved(
            db, user_id=None, provider=pid, source=CredentialSource.GLOBAL
        )
    async with SessionFactory() as session:
        return await _scoped_resolved(
            session, user_id=None, provider=pid, source=CredentialSource.GLOBAL
        )
