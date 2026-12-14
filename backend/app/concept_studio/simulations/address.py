"""Page-fault and TLB lookups. Paging translation stays in paging.py."""

from __future__ import annotations

RESIDENT = {1: 4, 3: 7}
TABLE = {1: (4, True), 3: (7, True), 4: (2, False)}


def page_fault(page: int) -> dict:
    asked = max(0, min(15, int(page)))
    frame = RESIDENT.get(asked)
    if frame is not None:
        return {"page": asked, "fault": False, "frame": frame, "loaded": False, "disk_block": None}
    return {"page": asked, "fault": True, "frame": 5, "loaded": True, "disk_block": asked}


def tlb_lookup(page: int, flushed: bool) -> dict:
    asked = max(0, min(15, int(page)))
    if not flushed and asked == 3:
        return {"page": asked, "hit": True, "frame": 7, "walked": False, "fault": False}
    entry = TABLE.get(asked)
    if entry is None or not entry[1]:
        return {"page": asked, "hit": False, "frame": None, "walked": True, "fault": True}
    return {"page": asked, "hit": False, "frame": entry[0], "walked": True, "fault": False}
