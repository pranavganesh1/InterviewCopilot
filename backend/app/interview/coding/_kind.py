"""Question-kind classification shared by the interviewer and the coding workspace."""

from typing import Literal

QuestionKind = Literal["coding", "code_read", "conceptual", "other"]

_CODING_AREA = (
    "dsa",
    "algorithm",
    "coding",
    "programming",
    "array",
    "string",
    "tree",
    "graph",
    "hashmap",
    "leetcode",
    "recursion",
    "dynamic programming",
)
_CODING_QUESTION = (
    "write a function",
    "write a method",
    "implement",
    "code this",
    "given an array",
    "time complexity",
    "space complexity",
    "constraints:",
    "example 1",
)
_CONCEPTUAL = ("explain", "what is", "what are", "describe", "compare", "why does")


def is_coding_question(question: str, question_area: str) -> bool:
    area = (question_area or "").lower()
    text = (question or "").lower()
    if any(key in area for key in _CODING_AREA):
        return True
    return any(key in text for key in _CODING_QUESTION)


def classify_question_kind(
    text: str,
    question_type: str | None,
    domain_profile: dict | None,
) -> QuestionKind:
    """Prefer the persisted question type. Keywords are the legacy fallback."""
    profile = domain_profile or {}
    uses_code = profile.get("uses_code")
    kind = (question_type or "").strip().lower()
    if kind == "coding":
        return "other" if uses_code is False else "coding"
    if kind == "code_read":
        return "other" if uses_code is False else "code_read"
    if kind == "conceptual":
        return "conceptual"
    if kind in {"behavioral", "mcq", "numeric", "case_study"}:
        return "other"
    if is_coding_question(text, ""):
        return "other" if uses_code is False else "coding"
    lowered = (text or "").strip().lower()
    if any(lowered.startswith(prefix) for prefix in _CONCEPTUAL):
        return "conceptual"
    return "other"
