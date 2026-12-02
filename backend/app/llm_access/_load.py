"""Database-backed loading for the resolution policy (I/O).

One ``SessionFactory`` session per public call. Keys come only through the public
``app.providers`` API; this module never touches ``provider_credentials`` directly.
"""

from collections.abc import Iterable
from typing import get_args
from uuid import UUID

import structlog
from sqlalchemy import or_, select, update
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.sqlalchemy import SessionFactory
from app.models.llm_access import AppSettingRow, LlmModelOrderRow
from app.models.user import User
from app.providers import ProviderId, load_materials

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
    Owner,
    Purpose,
    ResolvedEntry,
    SystemOwner,
    require_owner,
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


async def get_app_settings(keys: Iterable[str]) -> dict[str, AppSettingValue]:
    """Load multiple stored JSON app settings in one database query."""
    key_list = list(dict.fromkeys(keys))
    if not key_list:
        return {}
    async with SessionFactory() as db:
        rows = (
            (await db.execute(select(AppSettingRow).where(AppSettingRow.key.in_(key_list))))
            .scalars()
            .all()
        )
    return {row.key: row.value for row in rows}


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
    if user_id is None:  # the system owner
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


def _strict_bool(value: object, default: bool) -> bool:
    """Only a real boolean counts; anything else stored under the key means the default."""
    return value if isinstance(value, bool) else default


async def _free_onboarding(db) -> bool:
    row = await db.get(AppSettingRow, FREE_ONBOARDING_KEY)
    return _strict_bool(None if row is None else row.value, True)


async def _keys_by_scope(
    db, user_id: UUID | None
) -> tuple[dict[str, KeyMaterial], dict[str, KeyMaterial]]:
    """Enabled credentials as key material by provider: (user's own, admin's). One query."""
    scopes: list[UUID | None] = [None] if user_id is None else [user_id, None]
    own: dict[str, KeyMaterial] = {}
    admin: dict[str, KeyMaterial] = {}
    for item in await load_materials(db, user_ids=scopes):
        if not item.enabled:
            continue
        target = admin if item.user_id is None else own
        target[item.provider.value] = KeyMaterial(api_key=item.api_key, base_url=item.base_url)
    return own, admin


async def _orders(
    db, user_id: UUID | None
) -> tuple[list[OrderEntry], list[OrderEntry], EmbeddingChoice]:
    """(user's order, admin order, admin embedding choice). One query for both scopes."""
    condition = (
        LlmModelOrderRow.user_id.is_(None)
        if user_id is None
        else or_(LlmModelOrderRow.user_id == user_id, LlmModelOrderRow.user_id.is_(None))
    )
    rows = (await db.execute(select(LlmModelOrderRow).where(condition))).scalars().all()
    user_order: list[OrderEntry] = []
    admin_order: list[OrderEntry] = []
    embedding = DEFAULT_EMBEDDING
    for row in rows:
        entries = [OrderEntry.model_validate(e) for e in row.entries or []]
        if row.user_id is None:
            admin_order = entries
            if row.embedding:
                embedding = EmbeddingChoice.model_validate(row.embedding)
        else:
            user_order = entries
    return user_order, admin_order, embedding


async def load_order(user_id: UUID | None) -> list[OrderEntry]:
    """The saved model order of one scope (``None`` = admin default); empty if unset."""
    async with SessionFactory() as db:
        user_order, admin_order, _ = await _orders(db, user_id)
    return admin_order if user_id is None else user_order


async def load_embedding_choice() -> EmbeddingChoice:
    """The admin-chosen embedding model (default Gemini ``text-embedding-004``)."""
    async with SessionFactory() as db:
        _, _, embedding = await _orders(db, None)
    return embedding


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


def _scope(owner: Owner | None) -> UUID | None:
    """Storage scope of an owner: the user's id, or ``None`` (admin scope) for SYSTEM."""
    owner = require_owner(owner)
    return None if isinstance(owner, SystemOwner) else owner


async def get_access(owner: Owner | None) -> AccessDecision:
    """Decided access flags for the API to return (clients never re-derive them)."""
    user_id = _scope(owner)
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
        free = await _free_onboarding(db)
    return decide_access(profile, free_onboarding=free)


async def _select(
    owner: Owner | None,
    purpose: Purpose,
    *,
    embedding: bool = False,
) -> tuple[AccessProfile, list[ResolvedEntry], EmbeddingChoice]:
    """Load everything in one session (user, setting, orders, credentials: 4 queries,
    3 for a system call) and apply the policy. ``embedding`` resolves the admin
    embedding choice instead of the order."""
    user_id = _scope(owner)
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
        free = await _free_onboarding(db)
        user_order, admin_order, choice = await _orders(db, user_id)
        user_keys, admin_keys = await _keys_by_scope(db, user_id)
    if embedding:
        user_order = admin_order = [OrderEntry(provider=choice.provider, model=choice.model)]
    entries = select_entries(
        profile,
        purpose=purpose,
        user_order=[] if user_id is None else user_order,
        admin_order=admin_order,
        user_keys=user_keys,
        admin_keys=admin_keys,
        free_onboarding=free,
    )
    return profile, entries, choice


async def resolve_chain(
    owner: Owner | None, *, purpose: Purpose = "default"
) -> list[ResolvedEntry]:
    """Ordered usable model routes for a caller; raises ``LlmNotConfigured`` if none.

    ``owner`` is the user's id or ``SYSTEM``; ``None`` raises ``OwnerRequired``.
    """
    profile, entries, _ = await _select(owner, purpose)
    if not entries:
        log.info("llm_not_configured", purpose=purpose, system=isinstance(owner, SystemOwner))
        raise LlmNotConfigured(admin_side=profile.is_admin or profile.is_paid)
    return entries


async def resolve_embedding(owner: Owner | None) -> ResolvedEntry | None:
    """The admin-chosen embedding model with the owner's key, else the admin key if
    the owner may use admin keys, else ``None`` (content is not indexed)."""
    _, entries, _ = await _select(owner, "background", embedding=True)
    return entries[0] if entries else None
