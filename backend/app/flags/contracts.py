"""Public flag names. Values are the stable keys returned by the admin API."""

from enum import StrEnum


class Flag(StrEnum):
    EXPLORATIVE_INTERVIEWER = "explorative_interviewer"
    DEEP_DIVE = "deep_dive"
    STREAMING = "streaming"
    QDRANT_RETRIEVAL = "qdrant_retrieval"
    ANALYTICS = "analytics"
    ANSWER_PATTERNS = "answer_patterns"
    SPACED_REVISION = "spaced_revision"
    BEARER_AUTH = "bearer_auth"
