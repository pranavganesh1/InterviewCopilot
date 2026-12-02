"""Provider metadata (pure). No I/O, settings lookups or side effects."""

from dataclasses import dataclass

from .contracts import ProviderId


@dataclass(frozen=True)
class ProviderMeta:
    id: ProviderId
    display_name: str
    default_alias: str
    key_prefixes: tuple[str, ...]
    docs_url: str


_CATALOG: dict[ProviderId, ProviderMeta] = {
    ProviderId.GROQ: ProviderMeta(
        id=ProviderId.GROQ,
        display_name="Groq",
        default_alias="groq/openai/gpt-oss-120b",
        key_prefixes=("gsk_",),
        docs_url="https://console.groq.com/keys",
    ),
    ProviderId.GEMINI: ProviderMeta(
        id=ProviderId.GEMINI,
        display_name="Google Gemini",
        default_alias="gemini/gemini-flash-latest",
        key_prefixes=("AIza", "AQ."),
        docs_url="https://aistudio.google.com/app/apikey",
    ),
    ProviderId.OPENROUTER: ProviderMeta(
        id=ProviderId.OPENROUTER,
        display_name="OpenRouter",
        default_alias="openrouter/meta-llama/llama-3.3-70b-instruct",
        key_prefixes=("sk-or-v1-",),
        docs_url="https://openrouter.ai/keys",
    ),
    ProviderId.NIM: ProviderMeta(
        id=ProviderId.NIM,
        display_name="NVIDIA NIM",
        default_alias="nim/nvidia/nemotron-3.5-lightning-30b-a3b",
        key_prefixes=("nvapi-",),
        docs_url="https://build.nvidia.com/settings/api-keys",
    ),
    ProviderId.LOCAL: ProviderMeta(
        id=ProviderId.LOCAL,
        display_name="Local / OpenAI-compatible",
        default_alias="local/llama3.1:8b",
        key_prefixes=(),
        docs_url="https://ollama.com",
    ),
}


def all_providers() -> tuple[ProviderMeta, ...]:
    """Return every supported provider in declaration order."""
    return tuple(_CATALOG.values())


def get_provider(provider: ProviderId | str) -> ProviderMeta:
    """Look up metadata by provider id; raise ``KeyError`` for unknown ids."""
    try:
        return _CATALOG[ProviderId(provider)]
    except (KeyError, ValueError) as exc:
        raise KeyError(f"unknown provider: {provider!r}") from exc
