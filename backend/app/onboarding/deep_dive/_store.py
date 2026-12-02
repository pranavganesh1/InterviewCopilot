"""Mongo store for deep-dive runs and the dashboard prompt."""

from datetime import UTC, datetime
from typing import Literal

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.onboarding.deep_dive.contracts import COLLECTION, PROMPT_COLLECTION, DeepDiveRun

_indexes_ready = False


async def ensure_indexes(mongo_db: AsyncIOMotorDatabase) -> None:
    global _indexes_ready
    if _indexes_ready:
        return
    await mongo_db[COLLECTION].create_index(
        [("user_id", 1), ("status", 1)],
        name="deep_dive_user_status",
    )
    await mongo_db[PROMPT_COLLECTION].create_index(
        "user_id", unique=True, name="deep_dive_prompt_user"
    )
    _indexes_ready = True


async def save(mongo_db: AsyncIOMotorDatabase, run: DeepDiveRun) -> None:
    await ensure_indexes(mongo_db)
    await mongo_db[COLLECTION].replace_one(
        {"run_id": run.run_id},
        run.model_dump(mode="json"),
        upsert=True,
    )


async def get_active(mongo_db: AsyncIOMotorDatabase, user_id: str) -> DeepDiveRun | None:
    await ensure_indexes(mongo_db)
    doc = await mongo_db[COLLECTION].find_one({"user_id": user_id, "status": "active"})
    if doc is None:
        return None
    doc.pop("_id", None)
    return DeepDiveRun.model_validate(doc)


async def supersede_active(mongo_db: AsyncIOMotorDatabase, user_id: str) -> None:
    await ensure_indexes(mongo_db)
    await mongo_db[COLLECTION].update_many(
        {"user_id": user_id, "status": "active"},
        {
            "$set": {
                "status": "superseded",
                "completed_at": datetime.now(UTC).isoformat(),
            }
        },
    )


async def set_latest_resume(mongo_db: AsyncIOMotorDatabase, user_id: str, resume_id: str) -> None:
    """Point the prompt at a resume. A different id shows the prompt again."""
    await ensure_indexes(mongo_db)
    current = await mongo_db[PROMPT_COLLECTION].find_one({"user_id": user_id})
    same = current is not None and current.get("resume_id") == resume_id
    await mongo_db[PROMPT_COLLECTION].update_one(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "resume_id": resume_id,
                "dismissed": bool(current.get("dismissed")) if same else False,
            }
        },
        upsert=True,
    )


async def mark_prompt_dismissed(mongo_db: AsyncIOMotorDatabase, user_id: str) -> None:
    await ensure_indexes(mongo_db)
    current = await mongo_db[PROMPT_COLLECTION].find_one({"user_id": user_id}) or {}
    await mongo_db[PROMPT_COLLECTION].update_one(
        {"user_id": user_id},
        {
            "$set": {
                "user_id": user_id,
                "resume_id": current.get("resume_id"),
                "dismissed": True,
            }
        },
        upsert=True,
    )


async def prompt_state(mongo_db: AsyncIOMotorDatabase, user_id: str) -> Literal["show", "hidden"]:
    await ensure_indexes(mongo_db)
    current = await mongo_db[PROMPT_COLLECTION].find_one({"user_id": user_id}) or {}
    resume_id = current.get("resume_id")
    if current.get("dismissed"):
        return "hidden"
    query: dict = {"user_id": user_id, "status": {"$in": ["completed", "skipped"]}}
    if resume_id:
        query["resume_id"] = resume_id
    else:
        return "show"
    done = await mongo_db[COLLECTION].find_one(query)
    return "hidden" if done else "show"
