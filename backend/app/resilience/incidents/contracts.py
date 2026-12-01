"""Incident shape. One open document per phase, module, cause, and entity-key set."""

import hashlib
import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

COLLECTION = "incidents"
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class Incident(BaseModel):
    id: str
    fingerprint: str
    phase: str
    module: str
    cause: str
    entity_ids: dict[str, str] = Field(default_factory=dict)
    recent_entities: list[dict[str, str]] = Field(default_factory=list)
    sample_error: str
    count: int
    attempts: int
    first_seen: datetime
    last_seen: datetime
    status: Literal["open", "exhausted", "auto_resolved"]


def fingerprint(phase: str, module: str, cause: str, entity: dict | None) -> str:
    """Entity values are excluded so many sessions share one incident."""
    keys = ",".join(sorted(str(key) for key in (entity or {})))
    raw = f"{phase}|{module}|{cause}|{keys}"
    return hashlib.sha1(raw.encode()).hexdigest()


def sample_error(error: BaseException) -> str:
    text = f"{type(error).__name__}: {error}"
    return _EMAIL.sub("[redacted]", text)[:500]


def entity_ids(entity: dict | None) -> dict[str, str]:
    return {str(key): str(value) for key, value in (entity or {}).items()}
