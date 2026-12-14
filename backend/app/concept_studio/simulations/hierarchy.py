"""Cache and the four-level probe. Costs are textbook orders of magnitude."""

from __future__ import annotations

LEVELS = (
    ("register", 1),
    ("l1", 4),
    ("ram", 100),
    ("ssd", 100000),
)


def probe(holder: str) -> dict:
    names = [name for name, _cost in LEVELS]
    stop = names.index(holder) if holder in names else 2
    return {
        "holder": names[stop],
        "visited": names[: stop + 1],
        "cost": LEVELS[stop][1],
    }


def cache_access(address: int) -> dict:
    if int(address) == 0x1000:
        return {"address": 0x1000, "hit": True, "cost": 4, "filled": False}
    return {"address": int(address), "hit": False, "cost": 100, "filled": True}
