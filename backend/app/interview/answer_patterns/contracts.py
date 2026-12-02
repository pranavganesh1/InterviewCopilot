"""Habit tags shared by the detectors and the report."""

from typing import Literal

from pydantic import BaseModel

PatternName = Literal[
    "no_example",
    "no_tradeoff",
    "no_complexity",
    "rambling",
    "hedging",
    "jargon_without_explanation",
    "strong_structure",
]

HABIT_PATTERNS = (
    "no_example",
    "no_tradeoff",
    "no_complexity",
    "rambling",
    "hedging",
    "jargon_without_explanation",
)


class Habit(BaseModel):
    pattern: str
    occurrences: int
    opportunities: int
    rate: float
