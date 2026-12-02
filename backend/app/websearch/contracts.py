"""Contracts and setting keys for web search."""

from pydantic import BaseModel

WEBSEARCH_ENABLED_KEY = "websearch_enabled"
WEBSEARCH_URL_KEY = "websearch_url"
WEBSEARCH_MAX_RESULTS_KEY = "websearch_max_results"

DEFAULT_WEBSEARCH_ENABLED = True
DEFAULT_WEBSEARCH_URL = "http://searxng:8080"
DEFAULT_WEBSEARCH_MAX_RESULTS = 5


class WebHit(BaseModel):
    title: str
    url: str
    snippet: str
