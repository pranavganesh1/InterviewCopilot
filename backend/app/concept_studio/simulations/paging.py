"""Paging translation shared with the Concept Studio picture.

The page table occupies physical frames. The MMU stores the table's address,
not the table. An invalid or missing row is a fault and has no physical address.
"""

from __future__ import annotations

TABLE_FRAMES = (0, 1)


def translate(
    virtual_address: int, offset_bits: int, page_table: dict[int, tuple[int, bool]]
) -> dict:
    bits = max(4, min(12, int(offset_bits)))
    page_size = 1 << bits
    va = max(0, min(0xFFFF, int(virtual_address)))
    page = va // page_size
    offset = va % page_size
    entry = page_table.get(page)
    if entry is None or not entry[1]:
        return {
            "page_size": page_size,
            "page": page,
            "offset": offset,
            "frame": None,
            "physical": None,
            "fault": True,
            "fault_kind": "unmapped" if entry is None else "invalid",
            "table_frames": list(TABLE_FRAMES),
        }
    frame = int(entry[0])
    return {
        "page_size": page_size,
        "page": page,
        "offset": offset,
        "frame": frame,
        "physical": (frame * page_size) + offset,
        "fault": False,
        "fault_kind": "none",
        "table_frames": list(TABLE_FRAMES),
    }


def run_lab(
    virtual_address: int, page_size: int, frame: int, resident: bool, allowed: bool
) -> dict:
    """Selectable page size, frame, residency, and permission for the paging laboratory."""
    size = page_size if page_size in (256, 1024, 4096) else 256
    va = max(0, min(0xFFFF, int(virtual_address)))
    chosen = max(0, min(15, int(frame)))
    page = va // size
    offset = va % size
    if not allowed:
        kind = "forbidden"
        physical = None
        reason = (
            "The access is not allowed. The processor raises a fault, "
            "and the operating system does not load a page for it."
        )
    elif not resident:
        kind = "not-resident"
        physical = None
        reason = (
            "The page is allowed, but it is not in RAM. The processor faults. "
            "The operating system may bring the page in and retry. "
            "That is not automatically a disk read."
        )
    else:
        kind = "hit"
        physical = chosen * size + offset
        reason = (
            "The page is allowed and resident. "
            f"Physical address = {chosen} × {size} + {offset} = {physical}."
        )
    return {
        "page_size": size,
        "page": page,
        "offset": offset,
        "frame": chosen,
        "physical": physical,
        "kind": kind,
        "reason": reason,
    }


def worked_example() -> dict:
    """Page size 256, virtual address 0x0325, page 3 maps to frame 7."""
    table = {1: (4, True), 3: (7, True), 4: (2, False)}
    return translate(0x0325, 8, table)
