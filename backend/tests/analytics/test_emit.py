"""Analytics emit never takes the request down, and never carries answer text."""

import asyncio

import pytest

from app.analytics import emit
from app.flags import Flag, override_for_tests


async def test_emit_never_raises_when_nats_down(monkeypatch):
    async def boom(_payload: bytes) -> None:
        raise ConnectionError("nats down")

    monkeypatch.setattr("app.analytics._emit._publish", boom)
    emit("session_started", user_id="user-1", session_id="sess-1")
    await asyncio.sleep(0.05)


def test_emit_rejects_pii_keys():
    with pytest.raises(ValueError, match="pii_props"):
        emit("turn_answered", user_id="user-1", answer="the candidate wrote this")


def test_emit_noop_when_flag_off(monkeypatch):
    called = {"n": 0}

    async def boom(_payload: bytes) -> None:
        called["n"] += 1

    monkeypatch.setattr("app.analytics._emit._publish", boom)
    with override_for_tests(analytics=False):
        emit("session_started", user_id="user-1")
    assert called["n"] == 0
    assert Flag.ANALYTICS.value == "analytics"
