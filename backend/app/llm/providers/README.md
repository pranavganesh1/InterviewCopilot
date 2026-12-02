# llm.providers

## Owns

The alias registry: which provider backs a model name, what it can do, and the order the gateway tries them.

## Public API

`AliasSpec`, `Capabilities`, `get_alias`, `all_aliases`, `chain_for`, `enabled_aliases`.

## Inputs

`aliases.yaml` plus env `LLM_CHAIN_CHAT`, `LLM_CHAIN_JSON`, and `LLM_CHAIN_EMBED`. An alias is disabled when any name in `requires_env` is empty.

## Outputs

`chain_for` returns the enabled aliases for that role. Defaults are the current two-tier Groq then Gemini chains. `get_alias` raises `KeyError` for an unknown name.

## Storage

None. The file is read once per process.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| OpenRouter never runs | `OPENROUTER_API_KEY` is empty, so the alias is disabled |
| The chain order is wrong | `LLM_CHAIN_CHAT` / `LLM_CHAIN_JSON` |
| A local model times out at 30s | its capability `timeout_s` is 90; the caller passed an explicit shorter budget |
