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
        key_prefixes=("AIza",),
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
        default_alias="nim/meta/llama3-8b-instruct",
        key_prefixes=("nvapi-",),
        docs_url="https://build.nvidia.com/settings/api-keys",
    ),
}


# Flat constants for callers (e.g. API route validation) that do not need metadata.
PROVIDER_IDS: frozenset[str] = frozenset(pid.value for pid in ProviderId)
KEY_PREFIXES: dict[str, str] = {meta.id.value: meta.key_prefixes[0] for meta in _CATALOG.values()}


def all_providers() -> tuple[ProviderMeta, ...]:
    """Return every supported provider in declaration order."""
    return tuple(_CATALOG.values())


def get_provider(provider: ProviderId | str) -> ProviderMeta:
    """Look up metadata by provider id; raise ``KeyError`` for unknown ids."""
    try:
        return _CATALOG[ProviderId(provider)]
    except (KeyError, ValueError) as exc:
        raise KeyError(f"unknown provider: {provider!r}") from exc
