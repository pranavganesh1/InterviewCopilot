"""Encode one SSE event and the status → tokens → final sequence."""

import json
from collections.abc import AsyncIterator

from app.streaming._chunker import paced
from app.streaming.contracts import ERROR, FINAL, STATUS, TOKEN


def encode(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"


async def turn_events(payload: dict, *, question: str) -> AsyncIterator[str]:
    """The turn is already committed. This only paints the question."""
    yield encode(STATUS, {"state": "thinking"})
    async for piece in paced(question):
        yield encode(TOKEN, {"t": piece})
    yield encode(FINAL, payload)


def error_event(detail: str, retry_after: int) -> str:
    return encode(ERROR, {"detail": detail, "retry_after": retry_after})


def question_text(payload: dict) -> str:
    turn = payload.get("turn") if isinstance(payload, dict) else None
    if isinstance(turn, dict) and turn.get("question"):
        return str(turn["question"])
    if isinstance(payload, dict) and payload.get("reply"):
        return str(payload["reply"])
    return ""
