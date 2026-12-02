"""Facet text is appended to the owning vault item and then embedded."""

import uuid

import pytest

from app.db.sqlalchemy import SessionFactory
from app.models.user import User
from app.models.vault import VaultItem
from app.onboarding.deep_dive import DeepDiveReply, ExtractedFacet, NewAchievement, apply_reply

pytestmark = pytest.mark.asyncio


async def _user(session) -> User:
    user = User(google_sub=f"sub-{uuid.uuid4()}", email=f"dd-{uuid.uuid4()}@example.com")
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def _project(session, user: User, details: dict | None = None) -> VaultItem:
    item = VaultItem(
        user_id=user.id,
        category="project",
        title="Robot",
        details=details or {},
        source="resume",
    )
    session.add(item)
    await session.commit()
    await session.refresh(item)
    return item


def _reply(
    item_id: str, facet: str = "contribution", value: str = "I built the planner"
) -> DeepDiveReply:
    return DeepDiveReply(
        reply="next",
        extracted=[ExtractedFacet(vault_item_id=item_id, facet=facet, value=value)],  # type: ignore[arg-type]
    )


async def test_apply_sets_facet(clean_users_table):
    async with SessionFactory() as session:
        user = await _user(session)
        item = await _project(session, user)
        changed = await apply_reply(session, user.id, _reply(str(item.id)))
        await session.refresh(item)
    assert changed == [str(item.id)]
    assert item.details["contribution"] == "I built the planner"


async def test_apply_appends_existing_facet_and_dedupes(clean_users_table):
    async with SessionFactory() as session:
        user = await _user(session)
        item = await _project(session, user, {"contribution": "I built the planner"})
        await apply_reply(session, user.id, _reply(str(item.id), value="I tuned the controller"))
        await apply_reply(session, user.id, _reply(str(item.id), value="I tuned the controller"))
        await session.refresh(item)
    assert item.details["contribution"] == "I built the planner\n• I tuned the controller"


async def test_apply_creates_achievement_item(clean_users_table):
    async with SessionFactory() as session:
        user = await _user(session)
        reply = DeepDiveReply(
            reply="saved",
            new_achievements=[NewAchievement(title="Dean list", details={"note": "2024"})],
        )
        changed = await apply_reply(session, user.id, reply)
        created = await session.get(VaultItem, uuid.UUID(changed[0]))
    assert created is not None
    assert created.category == "achievement"
    assert created.title == "Dean list"


async def test_apply_ignores_foreign_item_id(clean_users_table):
    async with SessionFactory() as session:
        owner = await _user(session)
        other = await _user(session)
        item = await _project(session, owner)
        changed = await apply_reply(session, other.id, _reply(str(item.id), value="stolen"))
        await session.refresh(item)
    assert changed == []
    assert "contribution" not in (item.details or {})


async def test_apply_caps_length(clean_users_table):
    async with SessionFactory() as session:
        user = await _user(session)
        item = await _project(session, user, {"impact": "x" * 1490})
        await apply_reply(
            session, user.id, _reply(str(item.id), facet="impact", value="extra words")
        )
        await session.refresh(item)
    assert len(item.details["impact"]) == 1500


async def test_vectors_upserted_after_apply(clean_users_table, monkeypatch):
    seen: list = []

    async def _fake(docs, *, user_id):
        seen.extend(docs)

    monkeypatch.setattr("app.retrieval.upsert", _fake)
    async with SessionFactory() as session:
        user = await _user(session)
        item = await _project(session, user)
        await apply_reply(session, user.id, _reply(str(item.id)))
    assert seen and seen[0].collection == "vault_items"
    assert "Robot" in seen[0].text


async def test_qdrant_down_does_not_fail_apply(clean_users_table, monkeypatch):
    async def _boom(_docs, *, user_id):
        raise RuntimeError("qdrant down")

    monkeypatch.setattr("app.retrieval.upsert", _boom)
    async with SessionFactory() as session:
        user = await _user(session)
        item = await _project(session, user)
        changed = await apply_reply(session, user.id, _reply(str(item.id)))
        await session.refresh(item)
    assert changed == [str(item.id)]
    assert item.details["contribution"] == "I built the planner"
