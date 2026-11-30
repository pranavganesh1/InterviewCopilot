"""Feature flags: env defaults, overrides, and invalid values."""

import logging
import os

from app.core.config import get_settings
from app.flags import Flag, all_flags, is_enabled, override_for_tests

_ALWAYS_ON = {Flag.ANALYTICS.value, Flag.BEARER_AUTH.value}


def _clear_flag_env(monkeypatch) -> None:
    for key in list(os.environ):
        if key.startswith("FLAG_"):
            monkeypatch.delenv(key, raising=False)


def _set_env(monkeypatch, env: str) -> None:
    _clear_flag_env(monkeypatch)
    monkeypatch.setattr(get_settings(), "app_env", env)


def test_local_defaults_all_on(monkeypatch):
    _set_env(monkeypatch, "local")
    flags = all_flags()
    assert set(flags) == {flag.value for flag in Flag}
    assert all(flags.values())


def test_prod_defaults_off_except_analytics_and_bearer(monkeypatch):
    _set_env(monkeypatch, "prod")
    flags = all_flags()
    assert flags["analytics"] is True
    assert flags["bearer_auth"] is True
    for name, enabled in flags.items():
        if name not in _ALWAYS_ON:
            assert enabled is False


def test_env_override_false(monkeypatch):
    _set_env(monkeypatch, "local")
    monkeypatch.setenv("FLAG_STREAMING", "false")
    assert is_enabled(Flag.STREAMING) is False
    monkeypatch.setenv("FLAG_STREAMING", "0")
    assert is_enabled(Flag.STREAMING) is False
    monkeypatch.setenv("FLAG_STREAMING", "no")
    assert is_enabled(Flag.STREAMING) is False
    monkeypatch.setenv("FLAG_DEEP_DIVE", "YES")
    assert is_enabled(Flag.DEEP_DIVE) is True
    monkeypatch.setenv("FLAG_DEEP_DIVE", "1")
    assert is_enabled(Flag.DEEP_DIVE) is True


def test_invalid_env_value_falls_back_to_default_and_warns(monkeypatch, caplog):
    _set_env(monkeypatch, "local")
    monkeypatch.setenv("FLAG_EXPLORATIVE_INTERVIEWER", "ture")
    with caplog.at_level(logging.WARNING):
        assert is_enabled(Flag.EXPLORATIVE_INTERVIEWER) is True
    assert "ture" in caplog.text.lower() or "flag_invalid_env" in caplog.text


def test_override_for_tests_restores(monkeypatch):
    _set_env(monkeypatch, "local")
    assert is_enabled(Flag.STREAMING) is True
    with override_for_tests(streaming=False):
        assert is_enabled(Flag.STREAMING) is False
        assert is_enabled(Flag.ANALYTICS) is True
    assert is_enabled(Flag.STREAMING) is True
