"""Write extracted facets onto the vault, then refresh vectors."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.models.vault import VaultItem
from app.onboarding.deep_dive._turn import DeepDiveReply
from app.services.vault_service import upsert_vault_vectors

log = get_logger(__name__)
_CAP = 1500


def _merge(old: str, new: str) -> str:
    added = " ".join((new or "").split())
    if not added:
        return old or ""
    current = old or ""
    sentences = [part.strip() for part in current.replace("\n• ", "\n").split("\n") if part.strip()]
    if added in sentences or added == current.strip():
        return current[:_CAP]
    merged = f"{current}\n• {added}" if current.strip() else added
    return merged[:_CAP]


async def apply_reply(
    db: AsyncSession,
    user_id,
    reply: DeepDiveReply,
    *,
    source: str = "deep_dive",
) -> list[str]:
    owner = str(user_id)
    changed: list[str] = []
    for extracted in reply.extracted:
        try:
            item_id = uuid.UUID(str(extracted.vault_item_id))
        except ValueError:
            log.warning("deep_dive_foreign_item", vault_item_id=extracted.vault_item_id)
            continue
        item = await db.get(VaultItem, item_id)
        if item is None or str(item.user_id) != owner:
            log.warning("deep_dive_foreign_item", vault_item_id=extracted.vault_item_id)
            continue
        details = dict(item.details or {})
        details[extracted.facet] = _merge(str(details.get(extracted.facet) or ""), extracted.value)
        item.details = details
        changed.append(str(item.id))
    for achievement in reply.new_achievements:
        row = VaultItem(
            user_id=user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(owner),
            category="achievement",
            title=(achievement.title or "Achievement")[:255],
            details=dict(achievement.details or {}),
            source=source,
        )
        db.add(row)
        await db.flush()
        changed.append(str(row.id))
    await db.commit()
    if changed:
        try:
            await upsert_vault_vectors(db, user_id, changed)
        except Exception as exc:
            from app.resilience.incidents import record

            await record(
                "DEEP_DIVE_VECTORS",
                "onboarding.deep_dive",
                "connection",
                entity={"user_id": owner},
                error=exc,
                exhausted=False,
            )
    return changed
