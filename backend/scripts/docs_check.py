"""Check that documentation does not lie about the repository.

Run from anywhere with ``python scripts/docs_check.py`` (Makefile:
``make docs-check``). It verifies:

* relative links/paths in README.md resolve to real files or directories;
* .env.example has no duplicate keys;
* docs that used to carry hard-coded test counts now defer to ``make counts``.
"""

from __future__ import annotations

import argparse
import re
from collections.abc import Sequence
from pathlib import Path

# Documents that historically carried a hard-coded backend/Playwright count.
COUNT_DOCS = (
    "README.md",
    "docs/HLD DOC.md",
    "docs/superpowers/plans/2026-11-30-AGENT-PROMPT.md",
    "docs/superpowers/plans/2026-11-30-00-INDEX-adaptive-interviewer.md",
)

# The numbers that used to appear in those documents, plus the general shape of
# a count glued to a test-suite noun (future stale numbers).
_STALE_NUMBERS = re.compile(r"\b(?:276|94)\b")
_STALE_SHAPE = re.compile(
    r"(?i)\b\d+\+?\s*(?:backend(?:\s+pytest|\s+tests|\s+test\s+definitions)?"
    r"|playwright|e2e|pytest|scenarios?|specs?|test\s+definitions)\b"
)

_URL = re.compile(r"https?://\S+")
_MARKDOWN_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_BACKTICK = re.compile(r"`([^`\n]+)`")
_ENV_KEY = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=")
_TOP_LEVEL_FILES = frozenset({"Makefile", ".env.example", "LICENSE", "README.md"})
_REPO_PATH = re.compile(r"^(?:backend|frontend|infra|docs)/[^\s`'\"<>]+$")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def duplicate_env_keys(text: str) -> list[str]:
    """Return env keys declared more than once in an example env file."""
    seen: set[str] = set()
    duplicates: list[str] = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#"):
            continue
        match = _ENV_KEY.match(line)
        if match:
            key = match.group(1)
            if key in seen and key not in duplicates:
                duplicates.append(key)
            seen.add(key)
    return duplicates


def _readme_path_candidates(text: str) -> set[str]:
    """Collect relative path-like destinations and backticked repo paths."""
    candidates: set[str] = set()
    for match in _MARKDOWN_LINK.finditer(text):
        destination = match.group(1).strip()
        # Drop optional link titles: "[x](path \"title\")".
        destination = destination.split(' "', 1)[0].strip()
        if not destination or destination.startswith(("#", "http://", "https://", "mailto:")):
            continue
        if "://" in destination or "{" in destination or "<" in destination:
            continue
        candidates.add(destination)
    for match in _BACKTICK.finditer(text):
        value = match.group(1).strip()
        if value in _TOP_LEVEL_FILES or _REPO_PATH.match(value):
            candidates.add(value)
    return candidates


def find_broken_readme_paths(repo_root: Path) -> list[str]:
    """Return actionable ``README.md: path`` messages for missing paths."""
    readme = repo_root / "README.md"
    if not readme.is_file():
        return ["README.md: missing file"]
    broken: list[str] = []
    for candidate in sorted(_readme_path_candidates(_read(readme))):
        target = candidate.rstrip("/")
        if not (repo_root / target).exists():
            broken.append(f"README.md: {candidate}")
    return broken


def find_stale_counts(repo_root: Path) -> list[str]:
    """Return docs that still hard-code a backend/Playwright test count."""
    failures: list[str] = []
    for relative in COUNT_DOCS:
        path = repo_root / relative
        if not path.is_file():
            failures.append(f"{relative}: missing file")
            continue
        for number, raw_line in enumerate(_read(path).splitlines(), start=1):
            # URL-encoded badge text (e.g. "%20e2e") is not a test count.
            line = _URL.sub("", raw_line)
            if _STALE_NUMBERS.search(line) or _STALE_SHAPE.search(line):
                failures.append(f"{relative}:{number}: hard-coded test count")
    return failures


def run_checks(repo_root: Path) -> list[str]:
    """Run every docs-truth check and return all failures (empty means pass)."""
    failures: list[str] = []
    failures.extend(find_broken_readme_paths(repo_root))

    env_example = repo_root / ".env.example"
    if not env_example.is_file():
        failures.append(".env.example: missing file")
    else:
        for key in duplicate_env_keys(_read(env_example)):
            failures.append(f".env.example: duplicate key {key}")

    failures.extend(find_stale_counts(repo_root))
    return failures


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
        help="checkout root (defaults to the repository containing this script)",
    )
    args = parser.parse_args(argv)
    failures = run_checks(args.root)
    if failures:
        for failure in failures:
            print(f"docs-check FAIL: {failure}")
        return 1
    print("docs-check OK: README paths, .env.example keys and test counts are truthful")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
