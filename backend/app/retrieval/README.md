# retrieval

## Owns

Vector search over concept nodes and vault items. Qdrant is derived data.

## Public API

`VectorDoc`, `Hit`, `embed`, `upsert`, `search`, `delete_where`, `ensure_collections`, `get_store`.

## Inputs

`QDRANT_URL`, `QDRANT_API_KEY`, `EMBEDDING_MODEL`, `EMBEDDING_DIM`, and the `QDRANT_RETRIEVAL` flag. Embeddings come from the gateway `embedding` alias, or `mock_embedding` when `LLM_MODE=mock`.

## Outputs

`search` returns `list[Hit]` ordered by cosine similarity. Any failure returns `[]` and logs `module="retrieval"`.

## Storage

Qdrant collections `concepts` (payload `track_id`) and `vault_items` (payload `user_id`). Point ids are `uuid5(NAMESPACE_URL, "{collection}:{id}")`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Search always empty | flag `QDRANT_RETRIEVAL`, then `qdrant_unreachable` logs |
| Wrong neighbour | `mock_embedding` vs the live embedding alias in `infra/litellm/config.yaml` |
| Upsert accepted but search misses the point | payload filter keys (`user_id` / `track_id`) |
