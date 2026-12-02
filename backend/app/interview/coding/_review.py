"""Static coding review. Nothing here executes candidate code."""

import re

AI_REVIEWED_NOT_EXECUTED = "AI-reviewed, not executed"

CODING_STATIC_REVIEW_RULES = """
Coding answers (NOT executed):
- The candidate's code was NOT run in any sandbox or interpreter.
- Reason about correctness statically from the source text only.
- Never claim specific program outputs, test results, or measured runtimes.
- Give time/space complexity as estimates; say when you are uncertain.
- Do not invent compile or runtime errors you cannot justify from the code text.
"""

_BIG_O = re.compile(r"O\([^)]+\)")


def coding_review_rules() -> str:
    return CODING_STATIC_REVIEW_RULES


def normalize_complexity(text: str | None) -> str:
    """Keep a single Big-O expression when the model adds prose around it."""
    raw = str(text or "").strip()
    found = _BIG_O.findall(raw)
    if not found:
        return raw
    return found[0]
