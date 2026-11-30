"""Targeted tests for the docs-truth helper scripts.

These exercise pure filesystem helpers; no application infra is needed beyond
the shared session preflight. The final test checks the real checkout so that
``make docs-check`` and ``make counts`` stay truthful.
"""

from pathlib import Path

from scripts.count_tests import Counts, collect_counts, format_counts
from scripts.docs_check import (
    duplicate_env_keys,
    find_broken_readme_paths,
    find_stale_counts,
    run_checks,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _write(root: Path, relative: str, body: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    return path


def test_count_backend_definitions_and_files(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "backend/tests/test_one.py",
        "def test_alpha():\n    pass\n\nasync def test_beta():\n    pass\n"
        "    # def test_ignored():\n",
    )
    _write(
        tmp_path,
        "backend/tests/sub/test_two.py",
        "class TestThing:\n    def test_gamma(self):\n        pass\n",
    )
    counts = collect_counts(tmp_path)
    assert (counts.backend_definitions, counts.backend_files) == (3, 2)


def test_count_e2e_specs_and_blocks(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "frontend/e2e/flow.spec.ts",
        "test.describe('flow', () => {\n"
        "  test('first', async () => {});\n"
        "  // test('commented out', async () => {});\n"
        "  /* test('also commented'); */\n"
        "  test('second', async () => {});\n"
        "});\n",
    )
    _write(tmp_path, "frontend/e2e/readme.md", "not a spec: test('nope');\n")
    counts = collect_counts(tmp_path)
    assert counts.e2e_specs == 1
    assert counts.e2e_test_blocks == 2


def test_format_counts_labels() -> None:
    output = format_counts(Counts(12, 3, 4, 56))
    assert "backend test definitions: 12" in output
    assert "backend test files: 3" in output
    assert "e2e spec files: 4" in output
    assert "e2e test blocks: 56" in output


def test_duplicate_env_keys() -> None:
    assert duplicate_env_keys("A=1\nB=2\nA=3\n") == ["A"]
    assert duplicate_env_keys("# A=comment\nA=1\nB=2\n") == []
    assert duplicate_env_keys("A=1\nB=2\n") == []


def test_stale_counts_detected(tmp_path: Path) -> None:
    _write(tmp_path, "README.md", "make counts\n")
    stale_hld = "| Tests | 276 backend pytest tests, 94 Playwright tests |\n"
    _write(tmp_path, "docs/HLD DOC.md", stale_hld)
    _write(tmp_path, "docs/superpowers/plans/2026-11-30-AGENT-PROMPT.md", "~94 specs\n")
    stale_index = "docs/superpowers/plans/2026-11-30-00-INDEX-adaptive-interviewer.md"
    _write(tmp_path, stale_index, "276 backend\n")
    failures = find_stale_counts(tmp_path)
    assert any("HLD DOC.md" in f for f in failures)
    assert any("AGENT-PROMPT.md" in f for f in failures)
    assert any("00-INDEX" in f for f in failures)
    assert failures
    for rel in (
        "docs/HLD DOC.md",
        "docs/superpowers/plans/2026-11-30-AGENT-PROMPT.md",
        "docs/superpowers/plans/2026-11-30-00-INDEX-adaptive-interviewer.md",
    ):
        _write(tmp_path, rel, "see `make counts`\n")
    assert find_stale_counts(tmp_path) == []


def test_broken_readme_paths_detected(tmp_path: Path) -> None:
    _write(tmp_path, "backend/tests/.gitkeep", "")
    _write(
        tmp_path,
        "README.md",
        "[ok](backend/tests) [bad](missing/file.md) [remote](https://example.com) "
        "and `LICENSE` plus `Makefile`\n",
    )
    assert _write(tmp_path, "LICENSE", "MIT\n").exists()
    _write(tmp_path, "Makefile", "counts:\n")
    broken = find_broken_readme_paths(tmp_path)
    assert broken == ["README.md: missing/file.md"]


def test_real_repo_passes_docs_check() -> None:
    assert run_checks(REPO_ROOT) == []
