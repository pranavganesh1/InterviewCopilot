"""Model chains for a phase attempt. Order comes from the provider registry."""

from app.llm.providers import chain_for, get_alias


def fallback_chain(alias: str) -> list[str]:
    """Enabled chain for this alias. An unknown name stays as a one-item chain."""
    try:
        get_alias(alias)
    except KeyError:
        return [alias]
    chain = chain_for(alias)
    return chain or [alias]


def model_for(model: str, model_index: int) -> str:
    """Pick the chain entry for this attempt. An unknown alias stays as given."""
    chain = fallback_chain(model)
    index = min(max(int(model_index), 0), len(chain) - 1)
    return chain[index]
