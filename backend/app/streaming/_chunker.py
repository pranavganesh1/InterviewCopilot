"""Split finished question text into short typing chunks."""

import asyncio
import os


def chunks(text: str, *, size: int = 6) -> list[str]:
    body = text or ""
    if not body:
        return []
    return [body[index : index + size] for index in range(0, len(body), size)]


def chunk_delay_s() -> float:
    try:
        return max(0.0, float(os.environ.get("STREAM_CHUNK_DELAY_S", "0.04")))
    except ValueError:
        return 0.04


async def paced(text: str, *, size: int = 6, delay_s: float | None = None, cap_s: float = 2.5):
    """Yield ~6 character slices. Total sleep stays under cap_s."""
    parts = chunks(text, size=size)
    delay = chunk_delay_s() if delay_s is None else delay_s
    if parts and delay > 0 and len(parts) * delay > cap_s:
        delay = cap_s / len(parts)
    for part in parts:
        yield part
        if delay:
            await asyncio.sleep(delay)
