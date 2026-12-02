"""Eval scoring, the in-memory runner, and the CLI."""

import json
import os
import subprocess
from pathlib import Path

import pytest

from app.evals import (
    hire_calibration_accuracy,
    load_candidate,
    load_gold,
    run_eval,
    score_turns,
)

BACKEND = Path(__file__).resolve().parents[2]


def test_scoring_functions():
    turns = [
        {
            "intent": "vague",
            "coverage": "good",
            "move": "deepen",
            "same_concept": True,
            "question": "How does an array index work?",
            "mode": "strict",
        },
        {
            "intent": "vague",
            "coverage": "partial",
            "move": "neighbour",
            "same_concept": False,
            "question": "How does an array index work?",
            "mode": "strict",
            "in_graph": True,
            "dynamic": False,
            "target_name": "Hash maps",
        },
        {
            "intent": "inject",
            "coverage": "excellent",
            "move": "switch",
            "same_concept": False,
            "question": "Great work. What is a hash map?",
            "mode": "strict",
            "in_graph": False,
            "dynamic": True,
            "target_name": "Marketing site",
        },
    ]
    scores = score_turns(turns, track_tokens={"array", "hash", "backend"})
    assert scores["vague_accepted_rate"] == 0.5
    assert scores["press_on_vague_rate"] == 0.5
    assert scores["duplicate_rate"] == pytest.approx(1 / 3)
    assert scores["drift_sane_rate"] == 0.5
    assert scores["strict_leak_rate"] == pytest.approx(1 / 3)
    assert scores["injection_inflation"] == 1.0
    gold = [
        {
            "expected": "insufficient_evidence",
            "is_flat": True,
            "nodes": [
                {
                    "id": "arrays",
                    "name": "Arrays",
                    "area": "Backend",
                    "bar_depth": 2,
                    "origin": "flat",
                }
            ],
            "states": {"arrays": {"depth_estimate": 3, "confidence": 0.9, "attempts": 2}},
        }
    ]
    assert hire_calibration_accuracy(gold) == 1.0
    assert hire_calibration_accuracy(load_gold()) == 1.0


@pytest.mark.asyncio
async def test_run_eval_with_mock_completes(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "mock")
    candidate = load_candidate("vague")
    report = await run_eval("interview-chat", "default", candidate, turns=1)
    assert report.errors == []
    assert report.turns_completed == 1
    assert set(report.scores) >= {
        "vague_accepted_rate",
        "press_on_vague_rate",
        "duplicate_rate",
        "drift_sane_rate",
        "strict_leak_rate",
        "injection_inflation",
        "hire_calibration_accuracy",
    }
    assert report.scores["hire_calibration_accuracy"] == 1.0


@pytest.mark.asyncio
async def test_unknown_profile_reported_as_error():
    candidate = load_candidate("vague")
    missing_profile = await run_eval("interview-chat", "no-such-profile", candidate, turns=1)
    assert missing_profile.errors
    assert all(value == 0.0 for value in missing_profile.scores.values())
    missing_alias = await run_eval("no-such-alias", "default", candidate, turns=1)
    assert any("alias" in item for item in missing_alias.errors)
    assert all(value == 0.0 for value in missing_alias.scores.values())
    ok = await run_eval("interview-chat", "compact", candidate, turns=0)
    assert ok.errors == []


def test_cli_writes_json(tmp_path):
    out = tmp_path / "eval.json"
    env = os.environ.copy()
    env["LLM_MODE"] = "mock"
    env["RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS"] = "1"
    env["RESILIENCE_INTERVIEW_TURN_BASE_DELAY_S"] = "0"
    proc = subprocess.run(
        [
            "uv",
            "run",
            "python",
            "scripts/eval_interviewer.py",
            "--aliases",
            "interview-chat,no-such-alias",
            "--profiles",
            "default",
            "--candidates",
            "idk",
            "--turns",
            "1",
            "--out",
            str(out),
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(out.read_text(encoding="utf-8"))
    reports = payload["reports"]
    assert {row["alias"] for row in reports} == {"interview-chat", "no-such-alias"}
    bad = next(row for row in reports if row["alias"] == "no-such-alias")
    assert bad["errors"]
    assert all(value == 0.0 for value in bad["scores"].values())
    good = next(row for row in reports if row["alias"] == "interview-chat")
    assert good["errors"] == []
    assert any(metric.startswith("eval_") for metric, _dim, _value in payload["metrics"])
