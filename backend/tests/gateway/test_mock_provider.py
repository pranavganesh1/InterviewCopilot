"""Deterministic mock LLM: no network, scripted replies, normalised embeddings."""

import ast
import math
from pathlib import Path

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.gateway.llm import chat_completion
from app.gateway.mock import (
    MockMatch,
    clear_mock_responses,
    mock_embedding,
    register_mock_response,
)
from app.llm_access import SYSTEM

_ROOTS = [
    Path(__file__).resolve().parents[2] / "app" / "agents",
    Path(__file__).resolve().parents[2] / "app" / "services",
]


@pytest.fixture(autouse=True)
def _reset_mocks():
    clear_mock_responses()
    yield
    clear_mock_responses()


def _cosine(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


async def test_mock_mode_never_calls_http(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")

    async def _boom():
        raise AssertionError("http client constructed")

    class _Client:
        async def post(self, *_args, **_kwargs):
            raise AssertionError("http post")

    monkeypatch.setattr("app.gateway.llm.get_http_client", _boom)
    content = await chat_completion(
        _Client(),
        model="interview-chat",
        user_id=SYSTEM,
        meta={"agent": "interviewer"},
        messages=[{"role": "user", "content": "What is a hash map?"}],
    )
    assert isinstance(content, str) and content


async def test_registered_response_by_agent(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    register_mock_response(MockMatch(agent="feedback"), "REPORT")
    content = await chat_completion(
        model="structured-json",
        user_id=SYSTEM,
        meta={"agent": "feedback"},
        messages=[{"role": "user", "content": "score this"}],
    )
    assert content == "REPORT"


async def test_contains_match_beats_agent_only(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    messages = [{"role": "user", "content": "explain the sliding window"}]

    async def _ask() -> str:
        return await chat_completion(
            model="interview-chat",
            user_id=SYSTEM,
            meta={"agent": "interviewer"},
            messages=messages,
        )

    register_mock_response(MockMatch(agent="interviewer"), "AGENT")
    register_mock_response(MockMatch(agent="interviewer", contains="sliding"), "SLIDING")
    assert await _ask() == "SLIDING"
    clear_mock_responses()
    register_mock_response(MockMatch(agent="interviewer", contains="sliding"), "SLIDING")
    register_mock_response(MockMatch(agent="interviewer"), "AGENT")
    assert await _ask() == "SLIDING"


async def test_mock_logged_with_provider_mock(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    mongo = AsyncMongoMockClient()["testdb"]
    await chat_completion(
        model="interview-chat",
        user_id=SYSTEM,
        meta={"agent": "interviewer"},
        messages=[{"role": "user", "content": "hi"}],
        mongo_db=mongo,
    )
    log = await mongo.llm_call_logs.find_one({"provider": "mock"})
    assert log is not None
    assert log["model"] == "interview-chat"
    assert log["status"] == "ok"


async def test_mock_embedding_deterministic_and_normalised():
    dim = 768
    first = await mock_embedding("two pointers array", dim)
    again = await mock_embedding("two pointers array", dim)
    near = await mock_embedding("array two pointer technique", dim)
    far = await mock_embedding("photosynthesis", dim)
    assert first == again
    norm = math.sqrt(sum(value * value for value in first))
    assert abs(norm - 1.0) < 1e-6
    assert _cosine(first, near) > _cosine(first, far)


def test_all_agent_calls_tag_agent():
    missing: list[str] = []
    for root in _ROOTS:
        for path in root.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue
                func = node.func
                name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                if name not in {"structured_completion", "chat_completion"}:
                    continue
                if not any(kw.arg == "meta" for kw in node.keywords):
                    missing.append(f"{path.relative_to(root.parents[1])}:{node.lineno}")
    assert missing == []
