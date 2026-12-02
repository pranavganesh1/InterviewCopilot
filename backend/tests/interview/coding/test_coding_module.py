"""Coding helpers keep the previous kind rules and refuse to execute code."""

import pytest

from app.interview.coding import (
    DiagramArtifact,
    NoopRunner,
    classify_question_kind,
    coding_assist_level_spec,
    coding_review_rules,
    normalize_complexity,
)

# Captured from is_coding_question plus the persisted question_type, before the move.
EXAMPLES = [
    ("write a function that reverses a list", None, None, "coding"),
    ("implement a queue with two stacks", None, None, "coding"),
    ("what is the time complexity of this loop", None, None, "coding"),
    ("given an array of numbers, find a pair", None, None, "coding"),
    ("space complexity of the recursive solution", None, None, "coding"),
    ("constraints: n <= 10^5", None, None, "coding"),
    ("example 1: nums = [1,2]", None, None, "coding"),
    ("explain how a hash map handles collisions", None, None, "conceptual"),
    ("what is a binary heap", None, None, "conceptual"),
    ("describe your last project", None, None, "conceptual"),
    ("hello", None, None, "other"),
    ("write a function", "coding", {"uses_code": False}, "other"),
    ("read this snippet", "code_read", None, "code_read"),
    ("read this snippet", "code_read", {"uses_code": False}, "other"),
    ("tell me about a conflict", "behavioral", None, "other"),
    ("which option is correct", "mcq", None, "other"),
    ("explain slices", "conceptual", None, "conceptual"),
]


@pytest.mark.parametrize(("text", "question_type", "domain", "expected"), EXAMPLES)
def test_classify_matches_previous_behaviour(text, question_type, domain, expected):
    assert classify_question_kind(text, question_type, domain) == expected


def test_review_rules_still_forbid_execution():
    rules = coding_review_rules()
    assert "NOT executed" in rules
    assert "sandbox" in rules


def test_assist_ladder_has_five_levels():
    assert "hint" in coding_assist_level_spec(1)
    assert "pseudocode" in coding_assist_level_spec(3)
    assert "complete" in coding_assist_level_spec(5)


def test_normalize_complexity_keeps_big_o():
    assert normalize_complexity("about O(n) time") == "O(n)"
    assert normalize_complexity("O(n)") == "O(n)"
    assert normalize_complexity("") == ""


@pytest.mark.asyncio
async def test_noop_runner_refuses():
    with pytest.raises(NotImplementedError, match="execution sandbox not enabled"):
        await NoopRunner().run("python", "print(1)", [])


def test_diagram_artifact_schema():
    artifact = DiagramArtifact(kind="mermaid", content="graph TD; A-->B", caption="flow")
    assert artifact.model_dump()["kind"] == "mermaid"
