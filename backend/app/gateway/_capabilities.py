"""What a resolved model can do (JSON modes, timeout, price). Pure lookup, no I/O.

Models are arbitrary user-chosen ids, so only a short list is known to honour a JSON
schema. Everything else is assumed to support JSON mode without schema enforcement;
the schema-validate + repair path in ``structured_completion`` covers the gap.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Capabilities:
    json_schema: bool
    json_mode: bool
    timeout_s: float | None  # None = unknown provider; the gateway budgets the call itself
    cost_per_1k_in: float
    cost_per_1k_out: float


# litellm_model prefixes whose models are known to enforce ``json_schema``.
_JSON_SCHEMA_PREFIXES = ("gemini/", "groq/openai/gpt-oss")

# provider -> (timeout_s, cost_per_1k_in, cost_per_1k_out), public list-price estimates.
_PROVIDER_DEFAULTS: dict[str, tuple[float, float, float]] = {
    "gemini": (40.0, 0.0003, 0.0025),
    "groq": (30.0, 0.00015, 0.00075),
    "openrouter": (45.0, 0.0006, 0.0006),
    "nim": (30.0, 0.0006, 0.0006),
    "local": (90.0, 0.0, 0.0),
}


def provider_of(litellm_model: str | None) -> str | None:
    """Provider id of a resolved route (``openai/*`` is the local provider's route)."""
    if not litellm_model or "/" not in litellm_model:
        return None
    prefix = litellm_model.split("/", 1)[0]
    return "local" if prefix == "openai" else prefix


def capabilities_for(litellm_model: str | None) -> Capabilities:
    """Capability flags for one resolved route; unknown models get JSON mode only."""
    provider = provider_of(litellm_model)
    timeout_s, cost_in, cost_out = _PROVIDER_DEFAULTS.get(provider or "", (None, 0.0, 0.0))
    return Capabilities(
        json_schema=bool(litellm_model) and litellm_model.startswith(_JSON_SCHEMA_PREFIXES),
        json_mode=True,
        timeout_s=timeout_s,
        cost_per_1k_in=cost_in,
        cost_per_1k_out=cost_out,
    )
