# retrieval

## Owns

Vector search over concept nodes and vault items. Qdrant is derived data.

## Public API

`VectorDoc`, `Hit`, `embed(texts, *, user_id)`, `upsert(docs, *, user_id)`, `search(collection, text, *, filters, user_id, limit)`, `delete_where`, `ensure_collections`, `get_store(owner=None)`, `embeddings_available(owner)`.

`user_id` is the owner whose embedding key is used: a user id, or `llm_access.SYSTEM` for admin jobs (e.g. `reindex_all`). `None` raises `OwnerRequired`. Embedding reindex (after the admin changes the embedding model, or on an explicit admin request): `request_reindex(target, force=False)`, `get_reindex_state()`, `run_reindex_step()`. The run is persisted in `app_settings.embedding_reindex` (target, status `pending|running|done|failed|skipped`, cursor, stored count, attempts) and advanced in bounded steps by the healer worker, so a restart only pauses it; identical requests never start a duplicate, writes through a `NullStore` count as a failure, and a run gives up after 5 failed attempts until an admin re-triggers it (`POST /admin/providers/reindex`).

`delete_where` and `ensure_collections` embed nothing, so they need no key and still reach Qdrant when none is configured.

## Inputs

`QDRANT_URL`, `QDRANT_API_KEY`, `EMBEDDING_DIM`, and the `QDRANT_RETRIEVAL` flag. Embeddings use the admin-chosen embedding model (`app.llm_access.resolve_embedding`) with the owner's key, else the admin key when the owner may use it; without a usable key the store is a `NullStore` (empty results). `mock_embedding` when `LLM_MODE=mock`.

## Outputs

`search` returns `list[Hit]` ordered by cosine similarity. Any failure returns `[]` and logs `module="retrieval"`.

## Storage

Qdrant collections `concepts` (payload `track_id`) and `vault_items` (payload `user_id`). Point ids are `uuid5(NAMESPACE_URL, "{collection}:{id}")`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Search always empty | flag `QDRANT_RETRIEVAL`, then `qdrant_unreachable` logs, then whether the owner has a usable embedding key (`llm_access.resolve_embedding`) |
| Wrong neighbour | `mock_embedding` vs the live embedding model chosen on the admin order row |
| Upsert accepted but search misses the point | payload filter keys (`user_id` / `track_id`) |
