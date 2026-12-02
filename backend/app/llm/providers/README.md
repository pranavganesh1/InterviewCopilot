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

## Enabling OpenRouter

Set `OPENROUTER_API_KEY`. The chat and JSON aliases stay disabled until that variable is non-empty. Add `interview-chat-openrouter` to `LLM_CHAIN_CHAT` and `structured-json-openrouter` to `LLM_CHAIN_JSON` when you want them in the fallback order. LiteLLM already maps those names to `meta-llama/llama-3.3-70b-instruct`.

## Running Ollama locally

Start the server and pull the chat model:

```
ollama serve
ollama pull llama3.1:8b
```

Set `LOCAL_LLM_BASE_URL` to `http://host.docker.internal:11434/v1` when the API runs in Docker, or `http://127.0.0.1:11434/v1` when it runs on the host. Set `LOCAL_LLM_MODEL=llama3.1:8b`. Add `interview-chat-local` to `LLM_CHAIN_CHAT` (and `structured-json-local` to `LLM_CHAIN_JSON`) so the chain can fall through to it. Local aliases do not advertise JSON schema; structured calls use prompt-only JSON.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| OpenRouter never runs | `OPENROUTER_API_KEY` is empty, so the alias is disabled |
| The chain order is wrong | `LLM_CHAIN_CHAT` / `LLM_CHAIN_JSON` |
| A local model times out at 30s | its capability `timeout_s` is 90; the caller passed an explicit shorter budget |
