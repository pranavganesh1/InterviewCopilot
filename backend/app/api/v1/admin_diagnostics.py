"""Admin-only diagnostics: read-only, redacted operational snapshot.

Only names, booleans, versions and safe status labels leave this module. No
connection strings, env values, tokens, user data or exception messages.
"""

from __future__ import annotations

import platform
import tomllib
from importlib import metadata
from typing import Any

from fastapi import APIRouter, Depends, Request

from app.api.deps import require_admin
from app.core.config import PROJECT_ROOT, get_settings
from app.core.logging import get_logger
from app.models.user import User

log = get_logger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])

_DEPENDENCY_DISTRIBUTIONS = (
    "fastapi",
    "starlette",
    "sqlalchemy",
    "alembic",
    "structlog",
    "motor",
    "pymongo",
    "boto3",
    "langgraph",
    "nats-py",
    "pypdf",
    "httpx",
    "pyjwt",
    "authlib",
)


def _distribution_version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "unknown"


def _app_version() -> str:
    try:
        return metadata.version("interviewcopilot-backend")
    except metadata.PackageNotFoundError:
        pass
    for candidate in (PROJECT_ROOT / "backend" / "pyproject.toml", PROJECT_ROOT / "pyproject.toml"):
        if candidate.exists():
            with candidate.open("rb") as fh:
                return str(tomllib.load(fh)["project"]["version"])
    return "unknown"


def _migration_head() -> str:
    """Read the alembic head from migration scripts — no DB connection."""
    try:
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        for ini in (PROJECT_ROOT / "backend" / "alembic.ini", PROJECT_ROOT / "alembic.ini"):
            if ini.exists():
                heads = ScriptDirectory.from_config(Config(str(ini))).get_heads()
                if heads:
                    return heads[0]
    except Exception as exc:
        log.warning(
            "diagnostics_migration_head_unavailable",
            module=__name__,
            error_class=exc.__class__.__name__,
        )
    return "unknown"


def _readiness_summary(request: Request) -> dict[str, str]:
    """Cheap configuration/runtime labels — deliberately no active probes."""
    settings = get_settings()
    nats = getattr(request.app.state, "nats", None)
    return {
        "postgres": "configured" if settings.database_url else "missing",
        "mongo": (
            "configured"
            if settings.mongo_url and getattr(request.app.state, "mongo_db", None) is not None
            else "missing"
        ),
        "nats": (
            "connected"
            if nats is not None and getattr(nats, "is_connected", False)
            else "not_connected"
        ),
        "litellm": (
            "configured" if settings.litellm_url and settings.litellm_master_key else "missing"
        ),
        "s3": "configured" if getattr(request.app.state, "s3", None) is not None else "missing",
    }


def _feature_flags() -> dict[str, bool]:
    settings = get_settings()
    return {
        "oauth_enabled": bool(settings.oauth_enabled),
        "admin_portal_enabled": bool(settings.admin_email_set),
        "feedback_catch_up_enabled": settings.feedback_catch_up_interval_seconds > 0,
        "json_logs": settings.app_env != "local",
    }


def _dependency_versions() -> dict[str, str]:
    versions = {name: _distribution_version(name) for name in _DEPENDENCY_DISTRIBUTIONS}
    versions["python"] = platform.python_version()
    return versions


@router.get("/diagnostics")
async def diagnostics(
    request: Request,
    _admin: User = Depends(require_admin),
) -> dict[str, Any]:
    settings = get_settings()
    log.info("admin_diagnostics_viewed", module=__name__)
    return {
        "app": settings.app_name,
        "version": _app_version(),
        "app_env": settings.app_env,
        "migration_head": _migration_head(),
        "readiness": _readiness_summary(request),
        "features": _feature_flags(),
        "dependencies": _dependency_versions(),
    }
