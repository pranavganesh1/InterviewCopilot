"""Deterministic habit detectors."""

import pytest

from app.interview.answer_patterns import detect_patterns


def _long(sentence: str, words: int) -> str:
    return " ".join([sentence] * words)


@pytest.mark.parametrize(
    ("answer", "coding", "coverage", "fired"),
    [
        (_long("storage is abstract", 14), False, "partial", {"no_example"}),
        (
            _long("for example a list", 10),
            False,
            "partial",
            set(),
        ),
        ("I would use a loop over the buckets", True, "partial", {"no_complexity"}),
        ("The lookup is O(1) after hashing", True, "good", set()),
        ("I would use a loop", False, "partial", set()),
        (_long("word", 251), False, "partial", {"rambling", "no_example"}),
        (_long("word", 251), False, "good", {"no_example"}),
        ("I think maybe probably this is thin", False, "partial", {"hedging"}),
        ("The bucket stores colliding keys in a chain", False, "partial", set()),
    ],
)
def test_detectors(answer, coding, coverage, fired):
    found, _opportunities = detect_patterns(answer, coding=coding, coverage=coverage)
    assert found == fired
