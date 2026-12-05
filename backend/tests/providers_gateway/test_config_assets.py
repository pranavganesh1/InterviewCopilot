"""LiteLLM routes requests; the app owns credentials and fallback."""

from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parents[3] / "infra" / "litellm" / "config.yaml"


def test_litellm_configuration_keeps_credentials_and_fallback_in_the_app():
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    routes = {row["model_name"]: row["litellm_params"] for row in config["model_list"]}
    assert set(routes) == {"groq/*", "gemini/*", "openrouter/*", "nim/*", "openai/*"}
    assert not config.get("router_settings", {}).get("fallbacks")
    assert config["litellm_settings"]["num_retries"] == 0
    for name, params in routes.items():
        assert "api_key" not in params
        assert "fallbacks" not in params
        assert params.get("configurable_clientside_auth_params", []) == (
            ["api_base"] if name == "openai/*" else []
        )
