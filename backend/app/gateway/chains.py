"""Model chains for a phase attempt. Plan 2 will load these from config."""

FALLBACK_CHAINS: dict[str, list[str]] = {
    "interview-chat": ["interview-chat", "interview-chat-gemini"],
    "structured-json": ["structured-json", "structured-json-gemini"],
}


def model_for(model: str, model_index: int) -> str:
    """Pick the chain entry for this attempt. An unknown alias stays as given."""
    chain = FALLBACK_CHAINS.get(model) or [model]
    index = min(max(int(model_index), 0), len(chain) - 1)
    return chain[index]
