"""Shared user-id normalization for BYOK call threading (P6).

Callers pass an explicit ``user_id`` when they have one (ORM user id), or a
canonical UUID string in older ``meta`` payloads. This helper only normalizes
an identity that is already present — it never invents one, and an absent or
malformed value stays ``None`` so the gateway keeps its env-backed behavior.
"""

from uuid import UUID


def coerce_user_id(value: object) -> UUID | None:
    """Return a UUID for an explicit user id, else ``None``."""
    if value is None:
        return None
    if isinstance(value, UUID):
        return value
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None
