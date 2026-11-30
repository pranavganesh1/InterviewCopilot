"""Deterministic stand-in for the LLM gateway (dev, tests, evals)."""

from app.gateway.mock._scripts import (
    MockMatch,
    clear_mock_responses,
    complete_mock,
    mock_embedding,
    mock_mode_enabled,
    register_mock_response,
    with_agent,
)

__all__ = [
    "MockMatch",
    "clear_mock_responses",
    "complete_mock",
    "mock_embedding",
    "mock_mode_enabled",
    "register_mock_response",
    "with_agent",
]
