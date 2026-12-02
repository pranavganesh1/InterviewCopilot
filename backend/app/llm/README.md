# llm

## Owns

How the app chooses a model, renders a prompt, caps daily spend, and treats candidate text as untrusted. Provider details live in `llm.providers`.

## Public API

`get_alias`, `chain_for`, `enabled_aliases`, `AliasSpec`, `Capabilities`, `all_aliases`.

## Inputs

Alias YAML and the `LLM_CHAIN_*` environment variables.

## Outputs

An enabled fallback chain and the capability flags for one alias.

## Storage

None in this package. Cost counters land in Mongo from the budget module.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| The wrong model answers | `llm.providers` chain and `gateway.chains.model_for` |
| A provider is skipped at startup | its `requires_env` values are empty |
