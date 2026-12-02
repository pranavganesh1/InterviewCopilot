"""Normalise concept names so near-duplicates share one key."""

import re

_PUNCT = re.compile(r"[^a-z0-9\s]")
_SPACE = re.compile(r"[\s-]+")


def concept_key(name: str) -> str:
    text = (name or "").lower().replace("-", " ")
    text = _PUNCT.sub(" ", text)
    words = []
    for word in _SPACE.split(text):
        if not word:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        words.append(word)
    return " ".join(words)
