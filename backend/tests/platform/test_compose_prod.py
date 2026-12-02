"""Contract tests for the production-like Compose overlay.

The overlay is an *overlay*: it is always loaded on top of the development
file. These tests validate the merged model with ``docker compose config`` so
merge semantics (including list overrides) are checked, not just raw text.

Dummy values below are throwaway validation strings, never real credentials.
Assertions deliberately never include configuration output in failure text.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
DEV_COMPOSE = REPO_ROOT / "infra" / "docker-compose.yml"
PROD_COMPOSE = REPO_ROOT / "infra" / "docker-compose.prod.yml"
DOCKERFILE = REPO_ROOT / "backend" / "Dockerfile"

# Neutral placeholders: long enough to satisfy prod validators, distinct from
# one another, and meaningless outside this test process.
_DUMMY_ENV = {
    "POSTGRES_USER": "composecheck",
    "POSTGRES_PASSWORD": "composecheck-not-a-real-password",
    "POSTGRES_DB": "composecheck_db",
    "JWT_SECRET": "dummy-jwt-secret-for-compose-validation-only-0001",
    "SESSION_SECRET": "dummy-session-secret-for-compose-validation-only-0002",
    "LITELLM_MASTER_KEY": "dummy-litellm-key-for-compose-validation-only",
    "S3_ACCESS_KEY": "dummy-s3-access-key-for-compose-validation-only",
    "S3_SECRET_KEY": "dummy-s3-secret-key-for-compose-validation-only",
    "GOOGLE_CLIENT_ID": "dummy-google-client-id-for-compose-validation",
    "GOOGLE_CLIENT_SECRET": "dummy-google-client-secret-for-compose-validation",
    "GOOGLE_REDIRECT_URI": "http://localhost:8080/api/v1/auth/google/callback",
    "FRONTEND_URL": "http://localhost:8080",
    "ADMIN_EMAILS": "",
    "GROQ_API_KEY": "",
    "GEMINI_API_KEY": "",
    "NVIDIA_NIM_API_KEY": "",
    "FEEDBACK_CATCH_UP_INTERVAL_SECONDS": "300",
    "SEARXNG_SECRET": "dummy-searxng-secret-for-compose-validation-only",
}

_REQUIRED_SECRETS = (
    "JWT_SECRET",
    "SESSION_SECRET",
    "POSTGRES_PASSWORD",
    "LITELLM_MASTER_KEY",
    "S3_ACCESS_KEY",
    "S3_SECRET_KEY",
    "GOOGLE_CLIENT_ID",
    "GOOGLE_CLIENT_SECRET",
    "SEARXNG_SECRET",
)


def _compose(
    *,
    omit: tuple[str, ...] = (),
    quiet: bool = False,
    overlay: bool = True,
) -> subprocess.CompletedProcess[str]:
    """Render the dev or merged prod model with throwaway env values."""
    if shutil.which("docker") is None:
        pytest.skip("docker compose is required to validate the compose files")
    env = os.environ.copy()
    for key in _DUMMY_ENV:
        env.pop(key, None)
    env.update({key: value for key, value in _DUMMY_ENV.items() if key not in omit})
    files = ["-f", str(DEV_COMPOSE)]
    if overlay:
        files += ["-f", str(PROD_COMPOSE)]
    args = (
        ["docker", "compose", *files, "config", "-q"]
        if quiet
        else ["docker", "compose", *files, "config", "--format", "json"]
    )
    return subprocess.run(
        args,
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )


def _merged_config() -> dict:
    result = _compose()
    assert result.returncode == 0, "merged prod compose must render with dummy secrets"
    return json.loads(result.stdout)


def test_prod_compose_has_no_reload() -> None:
    config = _merged_config()
    for name, service in config["services"].items():
        for key in ("command", "entrypoint"):
            parts = service.get(key) or []
            assert "--reload" not in parts, f"{name}.{key} must not enable reload in prod"
    for name in ("backend-api", "backend-worker"):
        assert not config["services"][name].get("volumes"), f"{name} must run baked-in code"
    dockerfile = DOCKERFILE.read_text(encoding="utf-8")
    assert "--reload" not in dockerfile, "image default CMD must not enable reload"
    dev_compose = DEV_COMPOSE.read_text(encoding="utf-8")
    assert "--reload" in dev_compose, "dev compose must opt into reload explicitly"
    assert config["services"]["backend-api"]["environment"]["APP_ENV"] == "prod"


def test_prod_compose_requires_secrets() -> None:
    raw = PROD_COMPOSE.read_text(encoding="utf-8")
    for name in _REQUIRED_SECRETS:
        assert "${" + name + ":?" in raw, f"{name} must be required with the ${{VAR:?}} form"
    for name, result in ((name, _compose(omit=(name,), quiet=True)) for name in _REQUIRED_SECRETS):
        assert result.returncode != 0, f"{name} must not have a default in prod"
        assert name in result.stderr, f"missing {name} must be named in the compose error"
    assert _compose(quiet=True).returncode == 0, "prod config must render with all secrets supplied"

    config = _merged_config()
    backend_env = config["services"]["backend-api"]["environment"]
    assert backend_env["JWT_SECRET"] != backend_env["SESSION_SECRET"]
    # The dev-compose credentials must never survive into the prod model.
    assert "interview:interview@" not in json.dumps(config)


def test_prod_compose_does_not_publish_database_ports() -> None:
    config = _merged_config()
    internal_services = (
        "postgres",
        "mongo",
        "seaweedfs",
        "nats",
        "litellm",
        "qdrant",
        "searxng",
        "backend-api",
        "backend-worker",
        "migrate",
    )
    for name in internal_services:
        ports = config["services"].get(name, {}).get("ports", [])
        assert not ports, f"{name} must not publish host ports in prod"
    frontend_ports = config["services"]["frontend"].get("ports", [])
    assert frontend_ports, "frontend must remain the single public entry point"
    assert all(port["published"] == "8080" for port in frontend_ports)
    assert "0.0.0.0:" not in PROD_COMPOSE.read_text(encoding="utf-8")


def test_prod_compose_has_runtime_hardening() -> None:
    config = _merged_config()
    services = config["services"]
    for name, service in services.items():
        expected_restart = "no" if name == "migrate" else "unless-stopped"
        assert service.get("restart") == expected_restart, f"{name} restart policy"
        limits = service.get("deploy", {}).get("resources", {}).get("limits", {})
        assert limits.get("cpus") and limits.get("memory"), f"{name} resource limits"
        options = service.get("logging", {}).get("options", {})
        assert options.get("max-size") and options.get("max-file"), f"{name} log rotation"
        if name not in {"migrate", "nats"}:  # one-shot job; scratch image has no shell
            assert service.get("healthcheck"), f"{name} healthcheck"


def test_migrate_gates_app_services() -> None:
    config = _merged_config()
    services = config["services"]
    migrate_command = (services["migrate"].get("entrypoint") or []) + (
        services["migrate"].get("command") or []
    )
    assert any(part.endswith("alembic") for part in migrate_command)
    assert "upgrade" in migrate_command
    for name in ("backend-api", "backend-worker", "frontend"):
        dependency = services[name]["depends_on"].get("migrate")
        assert dependency, f"{name} must wait for migrations"
        assert dependency["condition"] == "service_completed_successfully"


def test_dev_compose_still_valid() -> None:
    raw = DEV_COMPOSE.read_text(encoding="utf-8")
    assert "DEVELOPMENT ONLY" in raw, "dev compose must carry an explicit warning header"
    result = _compose(overlay=False, quiet=True)
    assert result.returncode == 0, "dev compose must remain valid on its own"
