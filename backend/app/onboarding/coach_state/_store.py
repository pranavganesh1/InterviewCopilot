"""Mongo store for conversation-scoped coach context."""

from datetime import UTC, datetime

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.core.logging import get_logger
from app.onboarding.coach_state.contracts import COLLECTION, MIGRATION_NAME, MIGRATIONS

log = get_logger(__name__)

_indexes_ready = False


def _now() -> str:
    return datetime.now(UTC).isoformat()


async def ensure_indexes(mongo_db: AsyncIOMotorDatabase) -> None:
    global _indexes_ready
    if _indexes_ready:
        return
    await mongo_db[COLLECTION].create_index(
        [("user_id", 1), ("conversation_id", 1)],
        unique=True,
        name="uq_coach_context_user_conversation",
    )
    _indexes_ready = True


async def _conversation_id(
    mongo_db: AsyncIOMotorDatabase, user_id: str, conversation_id: str | None
) -> str:
    if conversation_id:
        return str(conversation_id)
    from app.services.conversation_store import ensure_active_conversation_id

    return await ensure_active_conversation_id(mongo_db, user_id)


def _normalize(raw: dict | None) -> dict:
    from app.services.conversation_store import normalize_coach_context

    return normalize_coach_context(raw)


async def get(
    mongo_db: AsyncIOMotorDatabase,
    user_id: str,
    conversation_id: str | None = None,
) -> dict:
    """Return the normalized context. A missing row is an empty context."""
    await ensure_indexes(mongo_db)
    cid = await _conversation_id(mongo_db, user_id, conversation_id)
    doc = await mongo_db[COLLECTION].find_one(
        {"user_id": user_id, "conversation_id": cid},
        {"context": 1},
    )
    return _normalize((doc or {}).get("context"))


async def set_context(
    mongo_db: AsyncIOMotorDatabase,
    user_id: str,
    context: dict,
    conversation_id: str | None = None,
) -> dict:
    await ensure_indexes(mongo_db)
    cid = await _conversation_id(mongo_db, user_id, conversation_id)
    payload = _normalize(context)
    now = _now()
    payload["updated_at"] = now
    await mongo_db[COLLECTION].update_one(
        {"user_id": user_id, "conversation_id": cid},
        {
            "$set": {
                "user_id": user_id,
                "conversation_id": cid,
                "context": payload,
                "updated_at": now,
            }
        },
        upsert=True,
    )
    return payload


async def merge(
    mongo_db: AsyncIOMotorDatabase,
    user_id: str,
    patch: dict,
    conversation_id: str | None = None,
) -> dict:
    cid = await _conversation_id(mongo_db, user_id, conversation_id)
    current = await get(mongo_db, user_id, cid)
    clearable = {
        "current_topic",
        "focus_kind",
        "last_assistant_question",
        "last_question_intent",
        "pending_followup",
    }
    merged = {**current}
    for key, value in (patch or {}).items():
        if value is None and key not in clearable:
            continue
        if key in clearable and value == "":
            merged[key] = None
        else:
            merged[key] = value
    for key in (
        "confirmed_facts",
        "asked_questions",
        "skipped_categories",
        "not_applicable_categories",
        "answers_received",
    ):
        if key in patch and isinstance(patch[key], list):
            merged[key] = _normalize({key: patch[key]})[key]
    if "background" in patch and isinstance(patch["background"], dict):
        merged["background"] = {**(current.get("background") or {}), **patch["background"]}
    return await set_context(mongo_db, user_id, merged, cid)


async def delete_for_conversation(
    mongo_db: AsyncIOMotorDatabase, user_id: str, conversation_id: str
) -> None:
    await ensure_indexes(mongo_db)
    await mongo_db[COLLECTION].delete_many(
        {"user_id": user_id, "conversation_id": str(conversation_id)}
    )


async def delete_for_user(mongo_db: AsyncIOMotorDatabase, user_id: str) -> None:
    await ensure_indexes(mongo_db)
    await mongo_db[COLLECTION].delete_many({"user_id": user_id})


async def migrate_legacy(mongo_db: AsyncIOMotorDatabase) -> int:
    """Copy embedded coach_context onto the active conversation, once."""
    await ensure_indexes(mongo_db)
    if await mongo_db[MIGRATIONS].find_one({"name": MIGRATION_NAME}):
        return 0
    from app.services.conversation_store import CONVERSATIONS, ensure_active_conversation_id

    moved = 0
    cursor = mongo_db[CONVERSATIONS].find({"coach_context": {"$exists": True}})
    async for doc in cursor:
        user_id = str(doc.get("user_id") or "")
        if not user_id:
            continue
        cid = doc.get("active_conversation_id")
        if not cid:
            cid = await ensure_active_conversation_id(mongo_db, user_id)
        await set_context(mongo_db, user_id, doc.get("coach_context") or {}, str(cid))
        await mongo_db[CONVERSATIONS].update_one(
            {"_id": doc["_id"]},
            {"$unset": {"coach_context": ""}},
        )
        moved += 1
    await mongo_db[MIGRATIONS].update_one(
        {"name": MIGRATION_NAME},
        {"$set": {"name": MIGRATION_NAME, "moved": moved, "at": _now()}},
        upsert=True,
    )
    log.info("coach_context_migrated", module="onboarding.coach_state", moved=moved)
    return moved
