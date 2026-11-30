"""The static edge must accept the app's largest payload plus multipart overhead."""

from __future__ import annotations

import re
from pathlib import Path

from app.core.security_headers import (
    CONTENT_SECURITY_POLICY,
    HSTS_HEADER,
    PERMISSIONS_POLICY,
)
from app.uploads import MAX_RESUME_BYTES

_NGINX_CONF = Path(__file__).resolve().parents[2] / "frontend" / "nginx.conf"
_UNITS = {"": 1, "k": 1024, "m": 1024 * 1024}


def _conf() -> str:
    return _NGINX_CONF.read_text(encoding="utf-8")


def _header(text: str, name: str) -> str:
    match = re.search(
        rf'^\s*add_header\s+{re.escape(name)}\s+"([^"]*)"\s+always;',
        text,
        re.MULTILINE,
    )
    assert match, f"nginx.conf must add {name} with 'always'"
    return match.group(1)


def test_nginx_body_limit_covers_app_limit():
    match = re.search(r"client_max_body_size\s+(\d+)\s*([kmKM]?)\s*;", _conf())
    assert match, "nginx.conf must set client_max_body_size"
    limit = int(match.group(1)) * _UNITS[match.group(2).lower()]
    # 10 MB resume + multipart encoding overhead, but not an unbounded body.
    assert MAX_RESUME_BYTES < limit <= MAX_RESUME_BYTES + 4 * 1024 * 1024


def test_nginx_headers_match_backend_policy():
    text = _conf()
    expected = {
        "Content-Security-Policy": CONTENT_SECURITY_POLICY,
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": PERMISSIONS_POLICY,
        **HSTS_HEADER,
    }
    for name, value in expected.items():
        assert _header(text, name) == value
