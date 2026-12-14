"""Instruction cycle, ALU, pipeline, branch, interrupt, and the system-call gate."""

from __future__ import annotations

PROGRAM = (
    {"pc": 0, "text": "LOAD R1, 2", "writes": "R1=2"},
    {"pc": 1, "text": "LOAD R2, 3", "writes": "R2=3"},
    {"pc": 2, "text": "ADD R3, R1, R2", "writes": "R3=5"},
    {"pc": 3, "text": "STORE R3", "writes": "MEM=5"},
)
NAMES = ("A", "B", "C", "D")


def instruction(index: int) -> dict:
    pc = max(0, min(len(PROGRAM) - 1, int(index)))
    return dict(PROGRAM[pc])


def alu(a: int, b: int) -> dict:
    return {"a": int(a), "b": int(b), "result": int(a) + int(b), "dest": "R3"}


def pipeline(cycle: int, stall: bool) -> dict:
    cycle_n = min(4, max(1, int(cycle)))
    if stall and cycle_n == 4:
        return {"stages": ["C", "B", None, "A"], "stall": True}
    stages: list[str | None] = []
    for stage in range(4):
        index = cycle_n - 1 - stage
        stages.append(NAMES[index] if 0 <= index < len(NAMES) else None)
    return {"stages": stages, "stall": False}


def branch(wrong: bool) -> dict:
    if wrong:
        return {"guess": "taken", "flushed": ["TAKEN"], "next": "OTHER"}
    return {"guess": "taken", "flushed": [], "next": "TAKEN"}


def interrupt(fire: bool) -> dict:
    if fire:
        return {"saved": 2, "handler": True, "pc": 2}
    return {"saved": None, "handler": False, "pc": 3}


def syscall(kind: str) -> dict:
    if kind == "write":
        return {"call": "write", "result": "4 bytes stored"}
    return {"call": "read", "result": "4 bytes loaded"}
