"""Deduped incident store. Other modules import only from this package."""

from app.resilience.incidents._store import list_incidents, record, resolve_matching, summary
from app.resilience.incidents.contracts import Incident

__all__ = [
    "Incident",
    "list_incidents",
    "record",
    "resolve_matching",
    "summary",
]
