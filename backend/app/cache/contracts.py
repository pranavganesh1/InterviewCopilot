"""Cache contracts. Redis is a named backend only — it is not implemented."""

from enum import StrEnum


class CacheBackendName(StrEnum):
    memory = "memory"
    mongo = "mongo"
    redis = "redis"
