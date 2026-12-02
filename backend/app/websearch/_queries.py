"""Query builders for tracks and concepts."""

from __future__ import annotations

import re

_WORD_RE = re.compile(r"[^\W_]+(?:[+#.-][^\W_]+)*", re.UNICODE)

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "have",
        "in",
        "into",
        "is",
        "looking",
        "of",
        "on",
        "or",
        "our",
        "role",
        "that",
        "the",
        "this",
        "to",
        "we",
        "will",
        "with",
        "you",
        "your",
    }
)


def _field(obj: object, name: str, default: str = "") -> str:
    val = obj.get(name, default) if isinstance(obj, dict) else getattr(obj, name, default)
    return " ".join(str(val or "").split())


def _jd_keywords(jd_text: str, *, exclude: set[str], limit: int = 8) -> list[str]:
    keywords: list[str] = []
    seen = set(exclude)
    for token in _WORD_RE.findall(jd_text or ""):
        low = token.lower()
        if len(low) < 2 or low in _STOPWORDS or low in seen:
            continue
        seen.add(low)
        keywords.append(token)
        if len(keywords) >= limit:
            break
    return keywords


def track_query(track: object) -> str | None:
    """Build a search query for a track, or ``None`` if subject and company are empty."""
    track_type = _field(track, "track_type", "topic").lower() or "topic"
    subject = _field(track, "subject")
    company = _field(track, "company")
    jd_text = _field(track, "jd_text")

    if not subject and not company:
        return None
    if track_type == "role":
        target = subject or company
        return f"{target} role interview topics"
    if track_type == "company_jd":
        base_parts = [part for part in (company, subject, "interview") if part]
        exclude = {
            tok.lower() for part in (company, subject) for tok in _WORD_RE.findall(part)
        }
        keywords = _jd_keywords(jd_text, exclude=exclude, limit=8)
        return " ".join([*base_parts, *keywords])
    target = subject or company
    return f"{target} interview questions"
