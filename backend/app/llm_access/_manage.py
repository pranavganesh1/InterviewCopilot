"""Admin and user management of model orders, onboarding switch and user access (I/O).

All rules live here so the API only reports decided values: who may select which
provider, whether a model is usable, which embedding models are allowed, and that an
admin account can never be restricted.
"""

from uuid import UUID

import structlog
from sqlalchemy import update

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.sqlalchemy import SessionFactory
from app.models.user import User
from app.providers import ProviderId

from ._load import (
    FREE_ONBOARDING_KEY,
    _free_onboarding,
    _keys_by_scope,
    _orders,
    _profile,
    _strict_bool,
    get_access,
    get_app_setting,
    save_order,
    set_app_setting,
)
from ._load import (
    set_paid as _set_paid,
)
from ._policy import _usable, select_entries
from ._requeue import requeue_needs_key
from .contracts import (
    EMBEDDING_MODELS,
    AccessDecision,
    AdminOrderView,
    EmbeddingChoice,
    OnboardingAccess,
    OrderEntry,
    OrderView,
    Owner,
    Purpose,
    ResolvedEntry,
    SystemOwner,
    require_owner,
)

log = structlog.get_logger(module="llm_access")

MAX_ORDER_ENTRIES = 10


def configurable_providers(*, is_admin: bool) -> list[ProviderId]:
    """Providers a caller may save credentials for. ``local`` (a server at a URL of the
    caller's choosing) is admin-only: a user-chosen URL would make the backend fetch
    arbitrary internal addresses."""
    return [p for p in ProviderId if p is not ProviderId.LOCAL or is_admin]


async def get_user_order_view(user_id: UUID) -> OrderView:
    """The user's order and the decided facts the profile page renders."""
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
        free = await _free_onboarding(db)
        user_order, admin_order, _ = await _orders(db, user_id)
        own_keys, admin_keys = await _keys_by_scope(db, user_id)
    can_use_admin = profile.is_admin or profile.is_paid
    selectable = [
        provider
        for provider in configurable_providers(is_admin=profile.is_admin)
        if can_use_admin or _usable(provider.value, own_keys.get(provider.value))
    ]
    usable = select_entries(
        profile,
        purpose="default",
        user_order=user_order,
        admin_order=admin_order,
        user_keys=own_keys,
        admin_keys=admin_keys,
        free_onboarding=free,
    )
    return OrderView(
        entries=user_order,
        uses_admin_default=not user_order,
        can_use_admin=can_use_admin,
        selectable_providers=selectable,
        has_usable_model=bool(usable),
    )


async def save_user_order(user_id: UUID, entries: list[OrderEntry]) -> OrderView:
    """Replace the user's order, resume their stalled jobs, and return the new view."""
    _check_entries(entries)
    allowed = set((await get_user_order_view(user_id)).selectable_providers)
    if any(entry.provider not in allowed for entry in entries):
        raise AppError(
            code="provider_not_selectable",
            message="Add a key for that provider before using it in your model order.",
            status_code=422,
        )
    await save_order(user_id, entries)
    await requeue_needs_key(user_id)
    return await get_user_order_view(user_id)


async def get_admin_order_view() -> AdminOrderView:
    async with SessionFactory() as db:
        _, admin_order, embedding = await _orders(db, None)
    return AdminOrderView(
        entries=admin_order, embedding=embedding, embedding_options=list(EMBEDDING_MODELS)
    )


async def save_admin_order(
    entries: list[OrderEntry], embedding: EmbeddingChoice | None
) -> tuple[AdminOrderView, bool]:
    """Replace the admin default order (and optionally the embedding model).

    Returns the new view and whether the embedding model changed (the caller reindexes).
    Stalled jobs of every user who can now resolve a model are re-queued.
    """
    _check_entries(entries)
    if embedding is not None and embedding not in EMBEDDING_MODELS:
        raise AppError(
            code="embedding_not_supported",
            message="Only 768-dimension embedding models can be used.",
            status_code=422,
        )
    before = (await get_admin_order_view()).embedding
    await save_order(None, entries, embedding=embedding)
    view = await get_admin_order_view()
    await requeue_needs_key()
    return view, view.embedding != before


def _check_entries(entries: list[OrderEntry]) -> None:
    if len(entries) > MAX_ORDER_ENTRIES:
        raise AppError(
            code="order_too_long",
            message=f"A model order can have at most {MAX_ORDER_ENTRIES} entries.",
            status_code=422,
        )


async def set_paid(user_id: UUID, is_paid: bool) -> bool:
    """Mark a user paid or unpaid; marking paid resumes their stalled jobs.

    Returns whether the user exists.
    """
    found = await _set_paid(user_id, is_paid)
    if found and is_paid:
        await requeue_needs_key(user_id)
    return found


async def get_free_onboarding() -> bool:
    """The admin switch for free onboarding on admin keys (default on)."""
    return _strict_bool(await get_app_setting(FREE_ONBOARDING_KEY, True), True)


async def set_free_onboarding(enabled: bool) -> bool:
    await set_app_setting(FREE_ONBOARDING_KEY, bool(enabled))
    await requeue_needs_key()
    return await get_free_onboarding()


async def update_user_access(
    user_id: UUID,
    *,
    is_paid: bool | None = None,
    onboarding_access: OnboardingAccess | None = None,
) -> AccessDecision | None:
    """Change a user's paid flag and/or onboarding override; ``None`` if the user is gone.

    Admin accounts are superusers and cannot be restricted: they get a 422.
    """
    async with SessionFactory() as db:
        user = await db.get(User, user_id)
    if user is None:
        return None
    if user.email.strip().lower() in get_settings().admin_email_set:
        raise AppError(
            code="admin_not_restrictable",
            message="Admin accounts cannot be restricted.",
            status_code=422,
        )
    changes: dict = {}
    if onboarding_access is not None:
        changes["onboarding_access"] = onboarding_access
    if is_paid is not None:
        changes["is_paid"] = is_paid
    if changes:
        async with SessionFactory() as db:  # one statement: both fields or neither
            await db.execute(update(User).where(User.id == user_id).values(**changes))
            await db.commit()
        if is_paid:
            await requeue_needs_key(user_id)
    return await get_access(user_id)


async def resolve_single(
    owner: Owner | None, entry: OrderEntry, purpose: Purpose = "default"
) -> ResolvedEntry | None:
    """Resolve ONE order entry for ``owner`` (used to test a row); ``None`` if unusable."""
    owner = require_owner(owner)
    user_id = None if isinstance(owner, SystemOwner) else owner
    async with SessionFactory() as db:
        profile = await _profile(db, user_id)
        free = await _free_onboarding(db)
        own_keys, admin_keys = await _keys_by_scope(db, user_id)
    resolved = select_entries(
        profile,
        purpose=purpose,
        user_order=[entry],
        admin_order=[entry],
        user_keys=own_keys,
        admin_keys=admin_keys,
        free_onboarding=free,
    )
    return resolved[0] if resolved else None
