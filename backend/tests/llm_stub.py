"""Test helper: give the gateway a fixed resolved model order instead of the database."""

from app.llm_access import ResolvedEntry

GROQ_MODEL = "groq/openai/gpt-oss-120b"


def entry(
    provider: str = "groq",
    model: str = "openai/gpt-oss-120b",
    *,
    key: str | None = "test-key",
    source: str = "user",
    api_base: str | None = None,
) -> ResolvedEntry:
    route = f"openai/{model}" if provider == "local" else f"{provider}/{model}"
    return ResolvedEntry(
        provider=provider, litellm_model=route, api_key=key, api_base=api_base, source=source
    )


def stub_resolved_chain(monkeypatch, *entries: ResolvedEntry) -> list[ResolvedEntry]:
    """Patch the gateway's resolver (chat and structured paths); defaults to one Groq entry."""
    chain = list(entries) or [entry()]

    async def fake(user_id, *, purpose="default"):
        return list(chain)

    monkeypatch.setattr("app.gateway.llm.resolve_chain", fake)
    monkeypatch.setattr("app.gateway.structured.resolve_chain", fake)
    return chain
