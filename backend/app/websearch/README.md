# websearch

## Owns

App-side web search via self-hosted SearXNG with query caching, single-flight request coalescing, untrusted-tag delimiting, and graceful degradation.

## Public API

`WebHit`, `search(query, *, limit=None)`, `notes_block(hits, *, max_chars=1500)`, `track_query(track)`, `concept_notes(track, node)`, plus the setting keys and defaults (`WEBSEARCH_ENABLED_KEY`, `WEBSEARCH_URL_KEY`, `WEBSEARCH_MAX_RESULTS_KEY`, `DEFAULT_WEBSEARCH_ENABLED`, `DEFAULT_WEBSEARCH_URL`, `DEFAULT_WEBSEARCH_MAX_RESULTS`).

## Inputs

- Database settings via `app.llm_access.get_app_setting`: `websearch_enabled` (default `True`), `websearch_url` (default `http://searxng:8080`), `websearch_max_results` (default `5`).
- SearXNG JSON endpoint `GET {url}/search?q=...&format=json` with a 3-second timeout.

## Outputs

`search` returns `list[WebHit]` and returns `[]` when disabled or on any HTTP/parse failure (logging a class-name-only warning). `notes_block` formats numbered `title — snippet (url)` lines trimmed to `max_chars` and wrapped with `wrap_untrusted("web", ...)`.

## Storage

Cached in `app.cache.read_through` under `websearch:v1:{sha256(normalised_query)}` for 7 days (empty results cached for 10 minutes).

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| `search` always returns `[]` | `websearch_enabled` / `websearch_url` in `app_settings`, `websearch_failed` warnings in logs, `searxng` container health |
| Stale empty results | 10-minute negative cache entry under `websearch:v1:*` |
| Duplicate HTTP calls under load | `_inflight_lock` in `_client.py` and `app.cache` backend configuration |
