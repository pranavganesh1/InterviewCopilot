# gateway/mock

## Owns

Deterministic LLM replies for local dev, tests and evals. No real provider calls.

## Public API

`MockMatch`, `register_mock_response`, `clear_mock_responses`, `complete_mock`, `mock_embedding`, `with_agent`.

## Inputs

`LLM_MODE=mock` (or a model name starting with `mock`), plus optional registrations. Per-agent defaults live in `backend/tests/fixtures/mock_llm/<agent>.json`.

## Outputs

Assistant text. Mongo `llm_call_logs` rows with `provider="mock"` when a database is passed. Embeddings are L2-normalised bag-of-words vectors.

## Storage

In-process registration list only. Nothing is written except the usual call log.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A test hit the network | `mock_mode_enabled` and `LLM_MODE` |
| Wrong script won | `MockMatch` specificity (`contains` beats agent-only) |
| Similar texts are not closer | `mock_embedding` token hashing |
