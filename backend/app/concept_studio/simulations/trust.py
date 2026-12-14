"""A process cannot read another process's memory. A pipe is an explicit copy."""

from __future__ import annotations


def isolation(action: str) -> dict:
    if action == "pipe":
        return {"allowed": True, "path": "pipe", "delivered": "hello", "memory_read": False}
    return {"allowed": False, "path": "reach", "delivered": None, "memory_read": False}
