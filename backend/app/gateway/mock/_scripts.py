"""Scripted mock responses. No network, no provider SDK."""

import hashlib
import json
import math
import os
import re
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel

from app.core.config import get_settings

_FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "mock_llm"
_TOKEN = re.compile(r"[a-z0-9]+")

ResponseFn = Callable[[list[dict], dict], str]
_registry: list[tuple["MockMatch", str | ResponseFn]] = []


class MockMatch(BaseModel):
    agent: str | None = None
    model: str | None = None
    contains: str | None = None


def register_mock_response(match: MockMatch, response: str | ResponseFn) -> None:
    _registry.append((match, response))


def clear_mock_responses() -> None:
    _registry.clear()


def with_agent(meta: dict | None, agent: str) -> dict:
    """Copy meta and set the agent tag the mock matcher reads."""
    merged = dict(meta or {})
    merged["agent"] = agent
    return merged


def mock_mode_enabled(model: str) -> bool:
    """Env wins over the cached Settings object so tests can flip LLM_MODE."""
    if model.startswith("mock"):
        return True
    raw = os.environ.get("LLM_MODE")
    if raw is not None and raw.strip():
        return raw.strip().lower() == "mock"
    return get_settings().llm_mode.strip().lower() == "mock"


def _last_user(messages: list[dict]) -> str:
    for message in reversed(messages):
        if message.get("role") == "user":
            return str(message.get("content") or "")
    return ""


def _specificity(match: MockMatch) -> int:
    # contains beats an agent-only registration; order does not matter.
    score = 0
    if match.contains is not None:
        score += 4
    if match.agent is not None:
        score += 2
    if match.model is not None:
        score += 2
    return score


def _matches(match: MockMatch, *, agent: str | None, model: str, last_user: str) -> bool:
    if match.agent is not None and match.agent != agent:
        return False
    if match.model is not None and match.model != model:
        return False
    return match.contains is None or match.contains in last_user


def _fallback(agent: str | None, response_format: dict | None) -> str:
    if agent:
        path = _FIXTURES / f"{agent}.json"
        if path.is_file():
            loaded = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(loaded, str):
                return loaded
            return json.dumps(loaded)
    if response_format is not None:
        return "{}"
    return "OK"


def resolve_mock_content(
    messages: list[dict],
    *,
    model: str,
    meta: dict | None,
    response_format: dict | None,
) -> str:
    agent = (meta or {}).get("agent")
    if not isinstance(agent, str):
        agent = None
    last_user = _last_user(messages)
    ranked: list[tuple[int, str | ResponseFn]] = []
    for match, response in _registry:
        if _matches(match, agent=agent, model=model, last_user=last_user):
            ranked.append((_specificity(match), response))
    if not ranked:
        return _fallback(agent, response_format)
    ranked.sort(key=lambda item: item[0], reverse=True)
    chosen = ranked[0][1]
    if callable(chosen):
        return chosen(messages, meta or {})
    return chosen


async def mock_embedding(text: str, dim: int) -> list[float]:
    """Bag-of-words vector: sha256(token) → bucket, then L2-normalised."""
    if dim < 1:
        raise ValueError("dim must be positive")
    vec = [0.0] * dim
    tokens = _TOKEN.findall(text.lower())
    for token in tokens:
        digest = hashlib.sha256(token.encode()).digest()
        bucket = int.from_bytes(digest[:4], "big") % dim
        vec[bucket] += 1.0
    norm = math.sqrt(sum(value * value for value in vec))
    if norm == 0.0:
        vec[0] = 1.0
        return vec
    return [value / norm for value in vec]


async def complete_mock(
    *,
    model: str,
    messages: list[dict],
    mongo_db,
    request_id: str | None,
    meta: dict | None,
    response_format: dict | None,
) -> str:
    from app.gateway.llm import llm_model_used

    content = resolve_mock_content(
        messages,
        model=model,
        meta=meta,
        response_format=response_format,
    )
    llm_model_used.set(model)
    if mongo_db is not None:
        doc = {
            "request_id": request_id,
            "model": model,
            "latency_ms": 0,
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "prompt_sha256": hashlib.sha256(repr(messages).encode()).hexdigest(),
            "status": "ok",
            "estimated_cost_usd": 0.0,
            **(meta or {}),
            "created_at": datetime.now(UTC),
        }
        doc["provider"] = "mock"
        await mongo_db.llm_call_logs.insert_one(doc)
    return content
