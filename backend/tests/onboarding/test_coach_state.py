"""Coach context is stored per conversation (RC-M1)."""

import uuid

import pytest

from app.db.mongo import get_mongo_db
from app.onboarding.coach_state import get, migrate_legacy
from app.onboarding.coach_state.contracts import COLLECTION, MIGRATION_NAME, MIGRATIONS
from app.services import conversation_store
from app.services.conversation_store import CONVERSATIONS

pytestmark = pytest.mark.asyncio


def _user() -> str:
    return f"coach-{uuid.uuid4()}"


async def _cleanup(user_id: str) -> None:
    db = get_mongo_db()
    await db[COLLECTION].delete_many({"user_id": user_id})
    await db[CONVERSATIONS].delete_many({"user_id": user_id})


async def test_new_conversation_starts_with_empty_context():
    user_id = _user()
    db = get_mongo_db()
    try:
        await conversation_store.set_coach_context(
            db, user_id, {"current_topic": "SQL", "focus_locked": True}
        )
        previous = await conversation_store.ensure_active_conversation_id(db, user_id)
        await conversation_store.start_new_conversation(
            db, user_id, title="New chat", reason="new_chat", reset_coach=True
        )
        active = await conversation_store.get_coach_context(db, user_id)
        assert active["current_topic"] is None
        assert active["focus_locked"] is False
        kept = await get(db, user_id, conversation_id=previous)
        assert kept["current_topic"] == "SQL"
        assert kept["focus_locked"] is True
    finally:
        await _cleanup(user_id)


async def test_switching_back_restores_context():
    user_id = _user()
    db = get_mongo_db()
    try:
        await conversation_store.merge_coach_context(db, user_id, {"current_topic": "SQL"})
        first = await conversation_store.ensure_active_conversation_id(db, user_id)
        await conversation_store.append_message(db, user_id, "user", "I know SQL.")
        await conversation_store.start_new_conversation(
            db, user_id, title="Second", reason="new_chat"
        )
        await conversation_store.merge_coach_context(db, user_id, {"current_topic": "APIs"})
        restored = await conversation_store.activate_conversation(db, user_id, first)
        assert restored is not None
        ctx = await conversation_store.get_coach_context(db, user_id)
        assert ctx["current_topic"] == "SQL"
    finally:
        await _cleanup(user_id)


async def test_delete_conversation_deletes_its_context():
    user_id = _user()
    db = get_mongo_db()
    try:
        await conversation_store.set_coach_context(db, user_id, {"current_topic": "Graphs"})
        cid = await conversation_store.ensure_active_conversation_id(db, user_id)
        deleted = await conversation_store.delete_conversation(db, user_id, cid)
        assert deleted is not None
        assert await db[COLLECTION].find_one({"user_id": user_id, "conversation_id": cid}) is None
        assert (await get(db, user_id, conversation_id=cid))["current_topic"] is None
    finally:
        await _cleanup(user_id)


async def test_migration_moves_legacy_context_once():
    user_id = _user()
    cid = str(uuid.uuid4())
    db = get_mongo_db()
    try:
        await db[MIGRATIONS].delete_one({"name": MIGRATION_NAME})
        await db[CONVERSATIONS].insert_one(
            {
                "user_id": user_id,
                "messages": [],
                "active_conversation_id": cid,
                "coach_context": {"current_topic": "Graphs", "focus_locked": True},
            }
        )
        first = await migrate_legacy(db)
        second = await migrate_legacy(db)
        assert first >= 1
        assert second == 0
        assert await db[COLLECTION].count_documents({"user_id": user_id}) == 1
        doc = await db[CONVERSATIONS].find_one({"user_id": user_id})
        assert doc is not None
        assert "coach_context" not in doc
        stored = await get(db, user_id, conversation_id=cid)
        assert stored["current_topic"] == "Graphs"
    finally:
        await _cleanup(user_id)


async def test_existing_onboarding_tests_still_pass():
    """Wrappers keep the shape onboarding state already reads."""
    user_id = _user()
    db = get_mongo_db()
    try:
        await conversation_store.merge_coach_context(
            db,
            user_id,
            {
                "asked_questions": ["What is SQL?"],
                "confirmed_facts": ["Uses Postgres"],
                "current_topic": "SQL",
                "skipped_categories": ["education"],
            },
        )
        ctx = await conversation_store.get_coach_context(db, user_id)
        assert ctx["asked_questions"] == ["What is SQL?"]
        assert ctx["confirmed_facts"] == ["Uses Postgres"]
        assert ctx["current_topic"] == "SQL"
        assert ctx["skipped_categories"] == ["education"]
    finally:
        await _cleanup(user_id)
