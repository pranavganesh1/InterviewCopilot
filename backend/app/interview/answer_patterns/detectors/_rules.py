"""Deterministic answer-habit detectors. No I/O."""

import re

_EXAMPLE = re.compile(
    r"for example|e\.g\.|for instance|in my project|when I|we built",
    re.IGNORECASE,
)
_COMPLEXITY = re.compile(r"O\(|complexity|\btime\b|\bspace\b", re.IGNORECASE)
_HEDGE = re.compile(r"I think|maybe|probably|not sure|I guess", re.IGNORECASE)
_DIGIT = re.compile(r"\d")


def _words(answer: str) -> list[str]:
    return [part for part in (answer or "").split() if part]


def detect_patterns(
    answer: str,
    *,
    coding: bool,
    coverage: str,
) -> tuple[set[str], set[str]]:
    """Return (fired, opportunities) for the four deterministic habits."""
    text = answer or ""
    words = _words(text)
    fired: set[str] = set()
    opportunities: set[str] = set()
    if len(words) >= 40:
        opportunities.add("no_example")
        if _EXAMPLE.search(text) is None and _DIGIT.search(text) is None:
            fired.add("no_example")
    if coding:
        opportunities.add("no_complexity")
        if _COMPLEXITY.search(text) is None:
            fired.add("no_complexity")
    if words:
        opportunities.add("rambling")
        opportunities.add("hedging")
    if len(words) > 250 and coverage in {"none", "partial"}:
        fired.add("rambling")
    hedges = len(_HEDGE.findall(text))
    if words and (hedges * 100 / len(words)) >= 3:
        fired.add("hedging")
    return fired, opportunities
