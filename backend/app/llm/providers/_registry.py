"""Load alias specs and build the config-driven fallback chain."""

import os
from pathlib import Path

import yaml

from app.core.logging import get_logger
from app.llm.providers.contracts import AliasSpec

log = get_logger(__name__)

_PATH = Path(__file__).with_name("aliases.yaml")
_HEADS = {"chat": "interview-chat", "json": "structured-json", "embedding": "embedding"}
_DEFAULTS = {
    "chat": "interview-chat,interview-chat-gemini",
    "json": "structured-json,structured-json-gemini",
    "embedding": "embedding",
}
_ENV = {"chat": "LLM_CHAIN_CHAT", "json": "LLM_CHAIN_JSON", "embedding": "LLM_CHAIN_EMBED"}
_warned: set[str] = set()
_specs: dict[str, AliasSpec] | None = None


def _load() -> dict[str, AliasSpec]:
    global _specs
    if _specs is None:
        raw = yaml.safe_load(_PATH.read_text(encoding="utf-8")) or {}
        _specs = {}
        for row in raw.get("aliases") or []:
            spec = AliasSpec.model_validate(row)
            _specs[spec.alias] = spec
    return _specs


def get_alias(alias: str) -> AliasSpec:
    specs = _load()
    if alias not in specs:
        raise KeyError(alias)
    return specs[alias]


def all_aliases() -> list[AliasSpec]:
    return list(_load().values())


def _present(name: str) -> bool:
    return bool(os.environ.get(name, "").strip())


def enabled_aliases() -> list[str]:
    enabled: list[str] = []
    for spec in _load().values():
        missing = [name for name in spec.requires_env if not _present(name)]
        if missing:
            if spec.alias not in _warned:
                _warned.add(spec.alias)
                log.warning(
                    "alias_disabled",
                    module="llm.providers",
                    alias=spec.alias,
                    missing=",".join(missing),
                )
            continue
        enabled.append(spec.alias)
    return enabled


def _configured(role: str) -> list[str]:
    raw = os.environ.get(_ENV[role], _DEFAULTS[role])
    names = [part.strip() for part in raw.split(",") if part.strip()]
    enabled = set(enabled_aliases())
    return [name for name in names if name in enabled]


def chain_for(role_alias: str) -> list[str]:
    """Enabled aliases for this role, in env order. Defaults match the two-tier chain."""
    spec = get_alias(role_alias)
    chain = _configured(spec.role)
    head = _HEADS[spec.role]
    if role_alias == head or (chain and role_alias == chain[0]):
        return chain
    if role_alias in chain:
        return [role_alias]
    return [role_alias] if role_alias in set(enabled_aliases()) else []
