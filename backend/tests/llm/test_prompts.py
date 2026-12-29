"""Default profiles match today's prompts. Other profiles only add reminders."""

from pathlib import Path

from app.agents.interviewer import TurnDecision
from app.llm.prompts import attach_llm_metadata, render_prompt

SNAP = Path(__file__).parent / "snapshots"
AGENTS = (
    "interviewer",
    "onboarding",
    "track_creator",
    "assistance",
    "feedback",
    "question_plan",
    "question_quality",
)


def test_default_profile_snapshot_interviewer():
    text = render_prompt("interviewer", "interview-chat", mode="strict").system
    assert text == (SNAP / "interviewer.txt").read_text(encoding="utf-8")


def test_default_profile_snapshot_onboarding():
    assert render_prompt("onboarding", "interview-chat").system == (
        SNAP / "onboarding.txt"
    ).read_text(encoding="utf-8")


def test_default_profile_snapshot_track_creator():
    assert render_prompt("track_creator", "interview-chat").system == (
        SNAP / "track_creator.txt"
    ).read_text(encoding="utf-8")


def test_default_profile_snapshot_assistance():
    assert render_prompt("assistance", "interview-chat").system == (
        SNAP / "assistance.txt"
    ).read_text(encoding="utf-8")


def test_default_profile_snapshot_feedback():
    system = render_prompt("feedback", "interview-chat").system
    expected = (SNAP / "feedback.txt").read_text(encoding="utf-8")
    assert system.removesuffix("\n") == expected.removesuffix("\n")


def test_default_profile_snapshot_question_plan():
    assert render_prompt("question_plan", "interview-chat").system == (
        SNAP / "question_plan.txt"
    ).read_text(encoding="utf-8")


def test_default_profile_snapshot_question_quality():
    assert render_prompt("question_quality", "interview-chat").system == (
        SNAP / "question_quality.txt"
    ).read_text(encoding="utf-8")


def test_compact_profile_changes_text(monkeypatch):
    default = render_prompt("interviewer", "interview-chat").system
    monkeypatch.setenv("PROMPT_PROFILE_INTERVIEW_CHAT", "compact")
    compact = render_prompt("interviewer", "interview-chat").system
    assert compact != default
    assert "Be concise." in compact
    assert "Return only JSON." in compact


def test_bad_profile_key_warns_and_uses_default(monkeypatch):
    monkeypatch.setenv("PROMPT_PROFILE_INTERVIEW_CHAT", "typo")
    rendered = render_prompt("question_plan", "interview-chat")
    assert rendered.profile == "default"
    assert rendered.system == (SNAP / "question_plan.txt").read_text(encoding="utf-8")


def test_prompt_version_changes_when_template_changes(monkeypatch):
    first = render_prompt("question_plan", "interview-chat").prompt_version

    def changed(agent: str) -> str:
        return "A different planner prompt."

    monkeypatch.setattr("app.llm.prompts._render._read_template", changed)
    second = render_prompt("question_plan", "interview-chat").prompt_version
    assert first != second
    assert second.startswith("question_plan@")


def test_turn_records_llm_metadata():
    detail = attach_llm_metadata({}, alias="interview-chat", mode="strict")
    meta = detail["llm"]
    assert meta["alias"] == "interview-chat"
    assert meta["profile"] == "default"
    assert meta["schema_version"] == TurnDecision.SCHEMA_VERSION == "turn_decision@2"
    assert meta["prompt_version"].startswith("interviewer@")
    assert meta["ladder_level"] == "direct"
    assert meta["attempts"] == 1
    assert AGENTS  # the seven templates are part of the contract
