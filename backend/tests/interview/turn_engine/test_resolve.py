"""Concept resolution: id, key, similar vector, otherwise dynamic."""

import uuid

import pytest

from app.interview.concept_graph import ConceptGraph, ConceptNode
from app.interview.turn_engine import resolve_target
from app.retrieval.contracts import Hit

OWNER = uuid.uuid4()


def _graph():
    nodes = [
        ConceptNode(id="two-pointer", name="Two Pointers", area="Arrays", bar_depth=2, weight=1)
    ]
    nodes.extend(
        ConceptNode(id=f"n{i}", name=f"Topic {i}", area="Arrays", bar_depth=2, weight=1)
        for i in range(5)
    )
    return ConceptGraph(nodes=nodes, edges=[])


@pytest.mark.asyncio
async def test_resolve_exact_key_and_similarity_and_dynamic(monkeypatch):
    exact_graph, node, added = await resolve_target(_graph(), "two-pointer", "t", user_id=OWNER)
    assert added is False and node.id == "two-pointer" and exact_graph is not None

    keyed, node, added = await resolve_target(_graph(), "two pointer", "t", user_id=OWNER)
    assert added is False and node.id == "two-pointer"

    async def high(collection, text, *, filters, user_id, limit=8):
        return [Hit(id="x", score=0.9, payload={"node_id": "two-pointer"})]

    monkeypatch.setattr("app.retrieval.search", high)
    similar, node, added = await resolve_target(_graph(), "pair scan", "t", user_id=OWNER)
    assert added is False and node.id == "two-pointer"

    async def low(collection, text, *, filters, user_id, limit=8):
        return [Hit(id="x", score=0.5, payload={"node_id": "two-pointer"})]

    stored = []

    async def fake_upsert(docs, *, user_id):
        assert user_id == OWNER
        stored.extend(docs)

    monkeypatch.setattr("app.retrieval.search", low)
    monkeypatch.setattr("app.retrieval.upsert", fake_upsert)
    updated, node, added = await resolve_target(_graph(), "bloom filters", "t", user_id=OWNER)
    assert added is True
    assert node.origin == "dynamic"
    assert node.bar_depth == 0
    assert stored
    assert len(updated.nodes) == 7
