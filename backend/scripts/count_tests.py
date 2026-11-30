"""Count test definitions from the filesystem so docs never carry stale numbers.

Run from anywhere with ``python scripts/count_tests.py`` (Makefile: ``make counts``).
The counts are derived from source, not from a hard-coded total in a document.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

# pytest discovers ``test_*.py`` / ``*_test.py``; a definition is a (possibly
# async) ``def test...`` at statement start, including methods inside classes.
_TEST_DEFINITION = re.compile(r"^\s*(?:async\s+)?def\s+test\w*\s*\(", re.MULTILINE)
_BACKEND_TEST_FILE = re.compile(r"^(?:test_.+|.+\_test)\.py$")

# Playwright blocks are calls to ``test(...)``. ``test.describe``,
# ``test.beforeEach`` and similar are intentionally not counted. Strip JS
# comments first so commented-out blocks are not reported as live tests.
_BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LINE_COMMENT = re.compile(r"//[^\n]*")
_TEST_BLOCK = re.compile(r"\btest\s*\(")


@dataclass(frozen=True)
class Counts:
    backend_definitions: int
    backend_files: int
    e2e_specs: int
    e2e_test_blocks: int


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _is_backend_test_file(path: Path) -> bool:
    return bool(_BACKEND_TEST_FILE.match(path.name))


def count_backend_tests(repo_root: Path) -> tuple[int, int]:
    """Return ``(definitions, files)`` for the backend pytest suite."""
    definitions = 0
    files = 0
    for path in sorted((repo_root / "backend" / "tests").rglob("*.py")):
        if not _is_backend_test_file(path):
            continue
        files += 1
        definitions += len(_TEST_DEFINITION.findall(_read(path)))
    return definitions, files


def _strip_js_comments(text: str) -> str:
    return _LINE_COMMENT.sub("", _BLOCK_COMMENT.sub("", text))


def count_e2e_tests(repo_root: Path) -> tuple[int, int]:
    """Return ``(spec_files, test_blocks)`` for the Playwright suite."""
    specs = 0
    blocks = 0
    e2e_dir = repo_root / "frontend" / "e2e"
    for path in sorted(e2e_dir.rglob("*.spec.ts")) + sorted(e2e_dir.rglob("*.spec.tsx")):
        if not path.is_file():
            continue
        specs += 1
        blocks += len(_TEST_BLOCK.findall(_strip_js_comments(_read(path))))
    return specs, blocks


def collect_counts(repo_root: Path) -> Counts:
    """Collect all four counts for a checkout root."""
    definitions, files = count_backend_tests(repo_root)
    specs, blocks = count_e2e_tests(repo_root)
    return Counts(definitions, files, specs, blocks)


def format_counts(counts: Counts) -> str:
    """Stable, machine- and human-readable output for ``make counts``."""
    return "\n".join(
        (
            f"backend test definitions: {counts.backend_definitions}",
            f"backend test files: {counts.backend_files}",
            f"e2e spec files: {counts.e2e_specs}",
            f"e2e test blocks: {counts.e2e_test_blocks}",
        )
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="checkout root (defaults to the repository containing this script)",
    )
    args = parser.parse_args(argv)
    print(format_counts(collect_counts(args.root)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
