"""Provider alias registry. Other modules import only from this package."""

from app.llm.providers._registry import all_aliases, chain_for, enabled_aliases, get_alias
from app.llm.providers.contracts import AliasSpec, Capabilities

__all__ = [
    "AliasSpec",
    "Capabilities",
    "all_aliases",
    "chain_for",
    "enabled_aliases",
    "get_alias",
]
