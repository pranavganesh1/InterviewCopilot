"""Cooldowns written to Mongo are visible to a process with an empty mirror."""

from mongomock_motor import AsyncMongoMockClient

from app.cache import cooldown_remaining, isolated_cooldown_mirror, set_cooldown, use_cooldown_db


async def test_cooldown_visible_across_instances():
    db = AsyncMongoMockClient()["cooldowns"]
    with use_cooldown_db(db):
        await set_cooldown("interview-chat", 30)
        with isolated_cooldown_mirror():
            remaining = await cooldown_remaining("interview-chat")
    assert remaining > 20
