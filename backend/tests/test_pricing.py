from app.gateway.pricing import estimate_cost_usd


def test_known_provider_cost():
    groq = estimate_cost_usd("groq/openai/gpt-oss-120b", 1_000_000, 1_000_000)
    gemini = estimate_cost_usd("gemini/gemini-flash-latest", 1_000_000, 1_000_000)
    assert groq > 0 and gemini > 0
    assert groq != gemini  # providers are priced differently


def test_nim_and_openrouter_cost():
    nim = estimate_cost_usd("nim/nvidia/nemotron", 1_000_000, 1_000_000)
    assert nim > 0
    assert nim != estimate_cost_usd("groq/openai/gpt-oss-120b", 1_000_000, 1_000_000)
    assert estimate_cost_usd("openrouter/meta-llama/x", 1_000_000, 0) > 0


def test_local_models_are_free():
    assert estimate_cost_usd("openai/llama3.1:8b", 1_000_000, 1_000_000) == 0.0


def test_unknown_rates_or_missing_tokens_have_no_estimate():
    assert estimate_cost_usd("mystery/model", 1000, 1000) is None
    assert estimate_cost_usd("interview-chat", 1000, 1000) is None  # a profile, not a route
    assert estimate_cost_usd("gemini/g", None, 1000) is None
    assert estimate_cost_usd("groq/model", 1, 0) > 0


def test_input_and_output_are_priced_separately():
    assert estimate_cost_usd("gemini/g", 1_000_000, 0) < estimate_cost_usd(
        "gemini/g", 1_000_000, 1_000_000
    )
