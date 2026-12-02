"""The session preflight must fail fast with one actionable instruction."""

from __future__ import annotations

import pytest

from tests import conftest


def test_preflight_failure_is_actionable(monkeypatch):
    exits: list[tuple[str, int]] = []
    monkeypatch.setattr(conftest, "tcp_reachable", lambda *_args, **_kwargs: False)
    monkeypatch.setattr(pytest, "exit", lambda msg, returncode=1: exits.append((msg, returncode)))

    conftest.run_preflight()

    marker = getattr(conftest.infra_preflight, "_fixture_function_marker", None)
    marker = marker or conftest.infra_preflight._pytestfixturefunction
    assert marker.scope == "session" and marker.autouse is True
    assert len(exits) == 1, "preflight must exit once, with a single message"
    message, returncode = exits[0]
    assert returncode != 0
    assert "\n" not in message, "one clear line, not a traceback"
    assert "Postgres" in message and "Mongo" in message
    assert "unreachable" in message.lower()
    assert "make test" in message, "must name the exact command to run"


def test_preflight_message_without_services_stays_silent():
    monkeypatch = pytest.MonkeyPatch()
    exits: list[tuple[str, int]] = []
    monkeypatch.setattr(conftest, "tcp_reachable", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(pytest, "exit", lambda msg, returncode=1: exits.append((msg, returncode)))
    try:
        conftest.run_preflight()
    finally:
        monkeypatch.undo()
    assert exits == []


def test_task_db_env_overrides_are_honored():
    task_db = "interviewcopilot_test_task4"
    assert conftest.resolve_database_url("", task_db).endswith(f"/{task_db}")
    assert conftest.resolve_mongo_db("interviewcopilot", task_db) == task_db
    # The application DB must never be selected, even via an override.
    assert conftest.resolve_database_url("", "interviewcopilot").endswith("/interviewcopilot_test")
    assert conftest.resolve_mongo_db("", "interviewcopilot") == "interviewcopilot_test"


def test_tcp_reachable_is_bounded_by_timeout(monkeypatch):
    seen: list[float] = []

    def _raise(address, timeout):
        seen.append(timeout)
        raise TimeoutError("simulated slow service")

    monkeypatch.setattr(conftest.socket, "create_connection", _raise)
    assert conftest.tcp_reachable("127.0.0.1", 65500, timeout=0.01) is False
    assert seen == [0.01]
