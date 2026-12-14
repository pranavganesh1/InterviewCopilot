"""Two cores can cache different copies of one line until they coordinate."""

from __future__ import annotations


def two_cores(writer: str, coordinated: bool) -> dict:
    which = "B" if writer == "B" else "A"
    a, b, memory = 1, 1, 1
    if which == "A":
        a = 9
    else:
        b = 9
    if coordinated:
        a = b = memory = 9
    return {"writer": which, "A": a, "B": b, "memory": memory, "stale": a != b}
