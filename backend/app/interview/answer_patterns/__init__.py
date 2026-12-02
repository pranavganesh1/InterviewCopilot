"""Answer-pattern coaching across sessions."""

from app.interview.answer_patterns._aggregate import (
    accumulate,
    habits_for_user,
    habits_to_show,
    persist_session_patterns,
    with_habits,
)
from app.interview.answer_patterns.contracts import HABIT_PATTERNS, Habit
from app.interview.answer_patterns.detectors import detect_patterns

__all__ = [
    "HABIT_PATTERNS",
    "Habit",
    "accumulate",
    "detect_patterns",
    "habits_for_user",
    "habits_to_show",
    "persist_session_patterns",
    "with_habits",
]
