"""Untrusted-text handling. Other modules import only from this package."""

from app.llm.safety._caps import cap_unsupported_coverage
from app.llm.safety._delimit import UNTRUSTED_RULE, looks_like_injection, wrap_untrusted

__all__ = [
    "UNTRUSTED_RULE",
    "cap_unsupported_coverage",
    "looks_like_injection",
    "wrap_untrusted",
]
