"""Standard response security headers for the HTTP edge.

This module only *defines* the mapping. Wiring it into middleware/nginx is the
job of the HTTP-edge-hardening task. Keeping the policy here gives one auditable
source of truth for CSP (including Monaco's blob workers) and HSTS.
"""

from __future__ import annotations

# Monaco creates web workers from blob URLs and injects a small amount of
# inline style at runtime; script sources stay same-origin only.
CONTENT_SECURITY_POLICY = (
    "default-src 'self'; "
    "worker-src 'self' blob:; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "connect-src 'self'; "
    "font-src 'self' data:; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none'; "
    "form-action 'self'"
)

PERMISSIONS_POLICY = (
    "camera=(), microphone=(), geolocation=(), payment=(), usb=(), "
    "accelerometer=(), gyroscope=(), magnetometer=()"
)

BASE_SECURITY_HEADERS: dict[str, str] = {
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": PERMISSIONS_POLICY,
}

HSTS_HEADER = {"Strict-Transport-Security": "max-age=31536000; includeSubDomains"}


def get_security_headers(app_env: str | None = None) -> dict[str, str]:
    """Return a fresh copy of the standard header mapping.

    HSTS is only present outside ``local`` so plain-HTTP development still
    works. An explicit ``app_env`` avoids importing config for callers that
    already have it.
    """
    headers = dict(BASE_SECURITY_HEADERS)
    if app_env is None:
        from app.core.config import get_settings

        app_env = get_settings().app_env
    if app_env.strip().lower() != "local":
        headers.update(HSTS_HEADER)
    return headers
