"""P3: OpenRouter config aliases must be opt-in and never leak a plaintext key."""

from pathlib import Path

import yaml

from app.core.config import Settings

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONFIG_PATH = _REPO_ROOT / "infra" / "litellm" / "config.yaml"

BYOK_ALIASES = {
    "interview-chat-groq-byok",
    "structured-json-groq-byok",
    "interview-chat-gemini-byok",
    "structured-json-gemini-byok",
    "interview-chat-openrouter-byok",
    "structured-json-openrouter-byok",
    "interview-chat-nim-byok",
    "structured-json-nim-byok",
}


def test_settings_expose_openrouter_fields_without_new_prod_requirement():
    assert Settings.model_fields["openrouter_api_key"].default == ""
    assert Settings.model_fields["provider_credentials_enabled"].default is True
    settings = Settings(app_env="local")
    assert settings.openrouter_base_url.startswith("https://openrouter.ai")


def test_litellm_config_adds_opt_in_openrouter_aliases_and_fallbacks():
    text = _CONFIG_PATH.read_text()
    config = yaml.safe_load(text)
    names = {item["model_name"] for item in config["model_list"]}
    fallbacks = config["router_settings"]["fallbacks"]

    assert "interview-chat-openrouter" in names
    assert "structured-json-openrouter" in names
    assert "interview-chat-openrouter-fallback" in names
    assert "structured-json-openrouter-fallback" in names
    assert names >= BYOK_ALIASES

    # Env placeholder (${OPENROUTER_API_KEY} notation) — never a literal key.
    assert "os.environ/OPENROUTER_API_KEY" in text
    assert "${OPENROUTER_API_KEY}" in text
    assert "sk-or-" not in text

    deployments = {item["model_name"]: item for item in config["model_list"]}
    for alias in ("interview-chat-openrouter", "structured-json-openrouter"):
        model = deployments[alias]["litellm_params"]["model"]
        assert model.startswith("openrouter/")
        assert deployments[alias]["litellm_params"]["api_key"] == "os.environ/OPENROUTER_API_KEY"

    # Same-provider fallbacks only: a per-request OpenRouter key is valid on both.
    assert {"interview-chat-openrouter": ["interview-chat-openrouter-fallback"]} in fallbacks
    assert {"structured-json-openrouter": ["structured-json-openrouter-fallback"]} in fallbacks

    # Existing default traffic is untouched: still Groq primary -> Gemini fallback.
    assert {"interview-chat": ["interview-chat-gemini"]} in fallbacks
    assert {"structured-json": ["structured-json-gemini"]} in fallbacks
    for mapping in fallbacks:
        for primary, alternatives in mapping.items():
            if primary in ("interview-chat", "structured-json"):
                assert alternatives == [f"{primary}-gemini"]

    # BYOK aliases have no LiteLLM-level fallback: with a per-request key, a
    # cross-provider fallback deployment would 401 (spike finding).
    for alias in BYOK_ALIASES:
        assert not any(alias in mapping for mapping in fallbacks)


def test_openrouter_aliases_are_not_configured_with_cross_provider_fallback_deployments():
    config = yaml.safe_load(_CONFIG_PATH.read_text())
    deployments = {item["model_name"]: item for item in config["model_list"]}
    for alias in BYOK_ALIASES:
        assert alias in deployments
        params = deployments[alias]["litellm_params"]
        assert "fallbacks" not in params
        assert isinstance(params["api_key"], str)
