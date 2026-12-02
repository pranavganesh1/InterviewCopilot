"""Public API for self-hosted SearXNG web search. Import from ``app.websearch`` only."""

from app.websearch._client import notes_block, search
from app.websearch._concepts import concept_notes
from app.websearch._queries import track_query
from app.websearch.contracts import (
    DEFAULT_WEBSEARCH_ENABLED,
    DEFAULT_WEBSEARCH_MAX_RESULTS,
    DEFAULT_WEBSEARCH_URL,
    WEBSEARCH_ENABLED_KEY,
    WEBSEARCH_MAX_RESULTS_KEY,
    WEBSEARCH_URL_KEY,
    WebHit,
)

__all__ = [
    "DEFAULT_WEBSEARCH_ENABLED",
    "DEFAULT_WEBSEARCH_MAX_RESULTS",
    "DEFAULT_WEBSEARCH_URL",
    "WEBSEARCH_ENABLED_KEY",
    "WEBSEARCH_MAX_RESULTS_KEY",
    "WEBSEARCH_URL_KEY",
    "WebHit",
    "concept_notes",
    "notes_block",
    "search",
    "track_query",
]
