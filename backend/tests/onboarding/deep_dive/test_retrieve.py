"""Relevant experience uses Qdrant order, then keyword overlap."""

import uuid

import pytest

from app.onboarding.deep_dive import relevant_experience
from app.retrieval.contracts import Hit

pytestmark = pytest.mark.asyncio


async def test_relevant_experience_qdrant_ranking(monkeypatch):
    async def _search(_collection, _text, *, filters, limit, user_id):
        del filters, limit, user_id
        return [
            Hit(id="b", score=0.9, payload={"title": "Parser", "text": "parser ranking"}),
            Hit(id="a", score=0.2, payload={"title": "Robot", "text": "robot"}),
        ]

    monkeypatch.setattr("app.onboarding.deep_dive._retrieve.search", _search)
    rows = await relevant_experience(str(uuid.uuid4()), "parser", limit=4)
    assert [row["id"] for row in rows] == ["b", "a"]


async def test_relevant_experience_keyword_fallback(monkeypatch):
    async def _search(*_args, **_kwargs):
        return []

    class _Item:
        def __init__(self, item_id, title, details):
            self.id = item_id
            self.title = title
            self.category = "project"
            self.details = details

    class _Session:
        async def __aenter__(self):
            return object()

        async def __aexit__(self, *_args):
            return False

    async def _items(_db, _user_id):
        return [
            _Item("1", "Robot", {"impact": "motors"}),
            _Item("2", "Parser", {"contribution": "ranking parser"}),
        ]

    monkeypatch.setattr("app.onboarding.deep_dive._retrieve.search", _search)
    monkeypatch.setattr("app.db.sqlalchemy.SessionFactory", lambda: _Session())
    monkeypatch.setattr("app.services.vault_service.list_items", _items)
    rows = await relevant_experience("00000000-0000-0000-0000-000000000001", "parser ranking")
    assert rows[0]["title"] == "Parser"
