"""Estimated LLM cost per call (M11).

Prices are planning estimates in USD per 1K tokens by provider (see
``_capabilities``). Unknown rates or incomplete usage have no estimate.
"""

from app.gateway._capabilities import capabilities_for


def estimate_cost_usd(
    model: str, prompt_tokens: int | None, completion_tokens: int | None
) -> float | None:
    """Estimated USD cost for one call on a resolved ``<provider>/<model>`` route."""
    caps = capabilities_for(model)
    if caps.timeout_s is None or prompt_tokens is None or completion_tokens is None:
        return None
    cost = (prompt_tokens / 1000) * caps.cost_per_1k_in
    cost += (completion_tokens / 1000) * caps.cost_per_1k_out
    return round(cost, 10)
