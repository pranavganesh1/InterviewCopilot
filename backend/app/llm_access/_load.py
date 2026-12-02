"""Database-backed loading for the resolution policy (I/O).

One ``SessionFactory`` session per public call. Keys come only through the public
``app.providers`` API; this module never touches ``provider_credentials`` directly.
"""

from typing import get_args
from uuid import UUID

import structlog
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.user import User
from app.providers import ProviderId, list_credentials, load_base_url, load_secret

from ._policy import decide_access, select_entries
from .contracts import (
    AccessDecision,
    AccessProfile,
    AppSettingValue,
    EmbeddingChoice,
    KeyMaterial,
    LlmNotConfigured,
    OnboardingAccess,
    OrderEntry,
    Purpose,
    ResolvedEntry,
)

log = structlog.get_logger(module="llm_access")

FREE_ONBOARDING_KEY = "free_onboarding_enabled"
DEFAULT_EMBEDDING = EmbeddingChoice(provider=ProviderId.GEMINI, model="text-embedding-004")


async def get_app_setting(
    key: str, default: AppSettingValue | None = None
) -> AppSettingValue | None:
    """Stored JSON value for ``key``, or ``default`` when unset."""
    async with SessionFactory() as db:
        row = await db.get(AppSettingRow, key)
    return default if row is None else row.value


async def set_app_setting(key: str, value: AppSettingValue) -> None:
    """Create or replace one app setting."""
    async with SessionFactory() as db:
        row = await db.get(AppSettingRow, key)
        if row is None:
            db.add(AppSettingRow(key=key, value=value))
        else:
            row.value = value
        await db.commit()
    log.info("app_setting_saved", key=key)


async def _profile(db, user_id: UUID | None) -> AccessProfile:
    if user_id is None:
        return AccessProfile(user_id=None, is_admin=True)
    user = await db.get(User, user_id)
    if user is None:
        return AccessProfile(user_id=user_id)
    return AccessProfile(
        user_id=user_id,
        is_admin=user.email.strip().lower() in get_settings().admin_email_set,
        is_paid=user.is_paid,
        onboarding_access=user.onboarding_access,
    )


async def set_onboarding_access(user_id: UUID, value: OnboardingAccess) -> bool:
    """Set a user's onboarding override; only ``default|allowed|blocked`` are accepted.

    Returns whether the user exists. Invalid values raise ``ValueError``.
    """
    if value not in get_args(OnboardingAccess):
        raise ValueError(f"onboarding_access must be one of {get_args(OnboardingAccess)}")
    async with SessionFactory() as db:
        result = await db.execute(
            update(User).where(User.id == user_id).values(onboarding_access=value)
        )
        await db.commit()
    return result.rowcount > 0


async def set_paid(user_id: UUID, is_paid: bool) -> bool:
    """Mark a user paid or unpaid; returns whether the user exists."""
    async with SessionFactory() as db:
        result = await db.execute(update(User).where(User.id == user_id).values(is_paid=is_paid))
        await db.commit()
    return result.rowcount > 0


async def _free_onboarding() -> bool:
    return bool(await get_app_setting(FREE_ONBOARDING_KEY, True))


async def _keys(db, user_id: UUID | None) -> dict[str, KeyMaterial]:
    """Enabled credentials of one scope, as key material by provider id."""
    keys: dict[str, KeyMaterial] = {}
    for masked in await list_credentials(db, user_id=user_id):
        if not masked.enabled:
            continue
        provider = masked.provider
        keys[provider.value] = KeyMaterial(
            api_key=await load_secret(db, user_id=user_id, provider=provider),
            base_url=await load_base_url(db, user_id=user_id, provider=provider),
        )
    return keys


async def _order(db, user_id: UUID | None) -> list[OrderEntry]:
    row = (
        await db.execute(select(LlmModelOrderRow).where(LlmModelOrderRow.user_id == user_id))
    ).scalar_one_or_none()
    return [OrderEntry.model_validate(e) for e in (row.entries if row else [])]


async def load_order(user_id: UUID | None) -> list[OrderEntry]:
    """The saved model order of one scope (``None`` = admin default); empty if unset."""
    async with SessionFactory() as db:
        return await _order(db, user_id)


async def load_embedding_choice() -> EmbeddingChoice:
    """The admin-chosen embedding model (default Gemini ``text-embedding-004``)."""
    async with SessionFactory() as db:
        row = (
            await db.execute(select(LlmModelOrderRow).where(LlmModelOrderRow.user_id.is_(None)))
        ).scalar_one_or_none()
    if row is None or not row.embedding:
        return DEFAULT_EMBEDDING
    return EmbeddingChoice.model_validate(row.embedding)


async def save_order(
    user_id: UUID | None,
    entries: list[OrderEntry],
    embedding: EmbeddingChoice | None = None,
) -> None:
    """Replace one scope's order. ``embedding`` (admin row only) is left unchanged when None."""
    if embedding is not None and user_id is not None:
        raise ValueError("the embedding model can only be set on the admin order")
    payload = [e.model_dump(mode="json") for e in entries]
    for attempt in (1, 2):
        try:
            async with SessionFactory() as db:
                row = (
                    await db.execute(
                        select(LlmModelOrderRow).where(LlmModelOrderRow.user_id == user_id)
                    )
                ).scalar_one_or_none()
                if row is None:
                    db.add(
                        LlmModelOrderRow(
                            user_id=user_id,
                            entries=payload,
                            embedding=embedding.model_dump(mode="json") if embedding else None,
                        )
                    )
                else:
                    row.entries = payload
                    if embedding is not None:
                        row.embedding = embedding.model_dump(mode="json")
                await db.commit()
            break
        except IntegrityError:
            # Concurrent first save of the same scope: the retry takes the update path.
            if attempt == 2:
                raise
    log.info(
        "model_order_saved", scope="admin" if user_id is None else "user", entries=len(payload)
    )


async def get_access(user_id: UUID | None) -> AccessDecision:
    """Decided access flags for the API to return (clients never re-derive them)."""
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
    return decide_access(profile, free_onboarding=await _free_onboarding())


async def _select(
    user_id: UUID | None,
    purpose: Purpose,
    *,
    order_override: list[OrderEntry] | None = None,
) -> tuple[AccessProfile, list[ResolvedEntry]]:
    free = await _free_onboarding()
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
        user_order = [] if user_id is None else await _order(db, user_id)
        admin_order = await _order(db, None)
        user_keys = {} if user_id is None else await _keys(db, user_id)
        admin_keys = await _keys(db, None)
    if order_override is not None:
        user_order, admin_order = order_override, order_override
    entries = select_entries(
        profile,
        purpose=purpose,
        user_order=user_order,
        admin_order=admin_order,
        user_keys=user_keys,
        admin_keys=admin_keys,
        free_onboarding=free,
    )
    return profile, entries


async def resolve_chain(
    user_id: UUID | None, *, purpose: Purpose = "default"
) -> list[ResolvedEntry]:
    """Ordered usable model routes for a caller; raises ``LlmNotConfigured`` if none."""
    profile, entries = await _select(user_id, purpose)
    if not entries:
        log.info("llm_not_configured", purpose=purpose, system=user_id is None)
        raise LlmNotConfigured(admin_side=profile.is_admin or profile.is_paid)
    return entries


async def resolve_embedding(user_id: UUID | None) -> ResolvedEntry | None:
    """The admin-chosen embedding model with the owner's key, else the admin key if
    the owner may use admin keys, else ``None`` (content is not indexed)."""
    choice = await load_embedding_choice()
    order = [OrderEntry(provider=choice.provider, model=choice.model)]
    _, entries = await _select(user_id, "background", order_override=order)
    return entries[0] if entries else None
