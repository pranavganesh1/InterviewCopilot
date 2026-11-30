"""Resolve feature flags from the environment at call time."""

import logging
import os
from collections.abc import Iterator
from contextlib import contextmanager

from app.core.config import get_settings
from app.core.logging import get_logger
from app.flags.contracts import Flag

log = get_logger(__name__)
_py_log = logging.getLogger("app.flags")

# Test overrides win over env. Keyed by Flag.value.
_overrides: dict[str, bool] = {}

_TRUE = {"1", "true", "yes"}
_FALSE = {"0", "false", "no"}
_ALWAYS_ON = frozenset({Flag.ANALYTICS, Flag.BEARER_AUTH})


def _default(flag: Flag) -> bool:
    if flag in _ALWAYS_ON:
        return True
    return get_settings().app_env == "local"


def _coerce(key: str) -> Flag:
    try:
        return Flag(key)
    except ValueError:
        return Flag[key]


def _warn_invalid(flag: Flag, raw: str) -> None:
    log.warning("flag_invalid_env", module="flags", flag=flag.value, value=raw)
    # stdlib so pytest caplog sees the warning even when structlog is not bridged.
    _py_log.warning("flag_invalid_env module=flags flag=%s value=%s", flag.value, raw)


def is_enabled(flag: Flag) -> bool:
    """True when the flag is on. Reads FLAG_<NAME> on every call."""
    if not isinstance(flag, Flag):
        flag = _coerce(str(flag))
    if flag.value in _overrides:
        return _overrides[flag.value]
    raw = os.environ.get(f"FLAG_{flag.name}")
    if raw is None or not raw.strip():
        return _default(flag)
    token = raw.strip().lower()
    if token in _TRUE:
        return True
    if token in _FALSE:
        return False
    _warn_invalid(flag, raw.strip())
    return _default(flag)


def all_flags() -> dict[str, bool]:
    return {flag.value: is_enabled(flag) for flag in Flag}


@contextmanager
def override_for_tests(**values: bool) -> Iterator[None]:
    """Temporarily force flags. Restores the previous overrides on exit."""
    previous = dict(_overrides)
    for key, enabled in values.items():
        _overrides[_coerce(key).value] = enabled
    try:
        yield
    finally:
        _overrides.clear()
        _overrides.update(previous)
