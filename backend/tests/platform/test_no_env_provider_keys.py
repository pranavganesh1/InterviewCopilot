"""Provider keys come only from the database: none in compose, env example or LiteLLM config."""

from pathlib import Path

import yaml

from app.core.config import Settings

REPO = Path(__file__).resolve().parents[3]
FORBIDDEN = (
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "NVIDIA_NIM_API_KEY",
    "OPENROUTER_API_KEY",
    "OPENROUTER_CHAT_MODEL",
    "OPENROUTER_JSON_MODEL",
    "LOCAL_LLM_BASE_URL",
    "LOCAL_LLM_MODEL",
    "LOCAL_EMBED_MODEL",
    "LLM_CHAIN_",
    "OR_SITE_URL",
    "OR_APP_NAME",
)


def test_no_provider_keys_in_compose_or_env_example():
    for path in (
        "infra/docker-compose.yml",
        "infra/docker-compose.prod.yml",
        ".env.example",
        "infra/litellm/config.yaml",
        "infra/k8s/base/secret.example.yaml",
    ):
        text = (REPO / path).read_text()
        for name in FORBIDDEN:
            assert name not in text, (path, name)


def test_litellm_config_is_wildcard_routes_without_keys():
    config = yaml.safe_load((REPO / "infra/litellm/config.yaml").read_text())
    names = [row["model_name"] for row in config["model_list"]]
    assert names == ["groq/*", "gemini/*", "openrouter/*", "nim/*", "openai/*"]
    assert "router_settings" not in config  # fallback is the app gateway's job
    for row in config["model_list"]:
        assert "api_key" not in row["litellm_params"]
    nim = next(row for row in config["model_list"] if row["model_name"] == "nim/*")
    assert nim["litellm_params"]["model"] == "openai/*"
    assert nim["litellm_params"]["api_base"] == "https://integrate.api.nvidia.com/v1"
    local = next(row for row in config["model_list"] if row["model_name"] == "openai/*")
    assert "api_base" not in local["litellm_params"]  # sent per request by the gateway
    # LiteLLM only accepts a client-supplied api_base on a deployment that opts in, and
    # only the local route may: the hosted providers must keep rejecting it.
    assert local["litellm_params"]["configurable_clientside_auth_params"] == ["api_base"]
    for row in config["model_list"]:
        if row["model_name"] != "openai/*":
            assert "configurable_clientside_auth_params" not in row["litellm_params"]


def test_settings_have_no_provider_key_fields():
    forbidden = {
        "groq_api_key",
        "gemini_api_key",
        "openrouter_api_key",
        "nvidia_nim_api_key",
        "openrouter_base_url",
        "embedding_model",
    }
    assert not forbidden & set(Settings.model_fields)
    assert not {
        name for name in Settings.model_fields if name.startswith(("local_llm", "llm_chain"))
    }
    assert {"litellm_master_key", "llm_mode", "embedding_dim"} <= set(Settings.model_fields)
