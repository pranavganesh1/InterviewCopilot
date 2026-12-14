"""File maps, DMA, and the RAM versus SSD fault path."""

from __future__ import annotations

FILE_BLOCKS = (2, 5, 9)
DMA_SIZES = (64, 128, 256)


def read_block(index: int) -> dict:
    asked = int(index)
    if asked < 0 or asked >= len(FILE_BLOCKS):
        return {"index": asked, "block": None, "fault": True}
    return {"index": asked, "block": FILE_BLOCKS[asked], "fault": False}


def dma(nbytes: int) -> dict:
    n = int(nbytes) if int(nbytes) in DMA_SIZES else 128
    return {"bytes": n, "chunks": n // 64, "cpu_ops": 2, "programmed_ops": n}


def ssd_versus_ram(resident: bool) -> dict:
    if resident:
        return {"where": "ram", "cost": 100, "ssd": False}
    return {"where": "ssd", "cost": 100000, "ssd": True}
