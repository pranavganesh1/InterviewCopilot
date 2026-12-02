"""Estimated LLM cost per call (M11).

Prices are PUBLIC LIST-PRICE ESTIMATES in USD per 1K tokens by provider (see
``_capabilities``): free-tier usage costs $0 today; these figures show what the same volume
would cost at scale. Models of unknown providers cost 0.0.
"""

from app.gateway._capabilities import capabilities_for, provider_of


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimated USD cost for one call on a resolved ``<provider>/<model>`` route."""
    if provider_of(model) is None:
        return 0.0
    caps = capabilities_for(model)
    if caps.timeout_s is None:  # unknown provider
        return 0.0
    cost = (prompt_tokens / 1000) * caps.cost_per_1k_in
    cost += (completion_tokens / 1000) * caps.cost_per_1k_out
    return round(cost, 6)
