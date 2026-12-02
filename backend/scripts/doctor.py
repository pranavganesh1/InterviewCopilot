"""Diagnose the local InterviewCopilot environment without disclosing secrets.

Usage (from the repository root)::

    make doctor
    cd backend && uv run python scripts/doctor.py

Every check prints PASS/FAIL plus a remediation. Secret *values* are never
printed: only key names and present/missing status appear in the report, and a
final redaction pass scrubs any value that slipped into a detail message.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

REDACTED = "<redacted>"

# Keys whose values must never reach stdout/stderr, plus every *_KEY, *_TOKEN,
# *_SECRET, *_PASSWORD and *_URL key discovered at runtime.
SECRET_ENV_NAMES = frozenset(
    {
        "JWT_SECRET",
        "SESSION_SECRET",
        "LITELLM_MASTER_KEY",
        "S3_SECRET_KEY",
        "S3_ACCESS_KEY",
        "GOOGLE_CLIENT_SECRET",
        "POSTGRES_PASSWORD",
        "DATABASE_URL",
        "MONGO_URL",
    }
)
_REDACT_SUFFIXES = ("_KEY", "_TOKEN", "_SECRET", "_PASSWORD", "_URL")

REQUIRED_ENV_KEYS = (
    "DATABASE_URL",
    "MONGO_URL",
    "NATS_URL",
    "POSTGRES_PASSWORD",
    "JWT_SECRET",
    "SESSION_SECRET",
    "LITELLM_MASTER_KEY",
    "S3_SECRET_KEY",
)
OPTIONAL_ENV_KEYS = (
    "GOOGLE_CLIENT_ID",
    "GOOGLE_CLIENT_SECRET",
    "S3_ACCESS_KEY",
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "NVIDIA_NIM_API_KEY",
)

SERVICE_PORTS = {"postgres": 5433, "mongo": 27018, "nats": 4222, "qdrant": 6333}


@dataclass(frozen=True)
class Check:
    """One diagnostic result; ``detail`` and ``fix`` are safe to print."""

    name: str
    ok: bool
    detail: str = ""
    fix: str = ""


def secret_values(env: Mapping[str, str]) -> list[str]:
    """Collect non-empty values of all keys that must be redacted."""
    values: set[str] = set()
    for key, value in env.items():
        upper = key.upper()
        is_secret = upper in SECRET_ENV_NAMES or upper.endswith(_REDACT_SUFFIXES)
        if is_secret and isinstance(value, str) and value.strip():
            values.add(value.strip())
    return sorted(values, key=len, reverse=True)


def redact_secrets(text: str, env: Mapping[str, str]) -> str:
    """Replace known secret values with a marker (longest value first)."""
    for value in secret_values(env):
        text = text.replace(value, REDACTED)
    return text


def render_report(checks: Sequence[Check], env: Mapping[str, str] | None = None) -> str:
    """Build the whole report; key status only, never a value."""
    env = dict(env or {})
    lines = ["InterviewCopilot doctor", "=====================", ""]
    for check in checks:
        status = "PASS" if check.ok else "FAIL"
        lines.append(f"[{status}] {check.name}: {check.detail}".rstrip())
        if not check.ok and check.fix:
            lines.append(f"       fix: {check.fix}")
    lines.extend(["", "Environment keys (values are never printed):"])
    for key in (*REQUIRED_ENV_KEYS, *OPTIONAL_ENV_KEYS):
        status = "present" if env.get(key, "").strip() else "missing"
        lines.append(f"  {key}: {status}")
    return redact_secrets("\n".join(lines) + "\n", env)


def required_services(compose_text: str) -> tuple[str, ...]:
    """Required test services; qdrant only when the compose file declares it."""
    services = ["postgres", "mongo", "nats"]
    if re.search(r"^\s{2}qdrant:\s*$", compose_text, re.M):
        services.append("qdrant")
    return tuple(services)


def port_open(port: int, *, timeout: float = 1.0) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=timeout):
            return True
    except OSError:
        return False


def load_env(root: Path, env: Mapping[str, str] | None) -> dict[str, str]:
    """Merge the on-disk .env into the supplied environment (no logging)."""
    merged = dict(os.environ if env is None else env)
    dotenv = root / ".env"
    if dotenv.is_file():
        for line in dotenv.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            merged.setdefault(key.strip(), value.strip().strip("\"'"))
    return merged


def check_docker() -> Check:
    if shutil.which("docker") is None:
        return Check("Docker CLI", False, "not installed", "install Docker Desktop and start it")
    try:
        result = subprocess.run(
            ["docker", "info", "--format", "{{.ServerVersion}}"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return Check("Docker daemon", False, "unreachable within 10s", "start Docker Desktop")
    if result.returncode != 0:
        return Check("Docker daemon", False, "not responding", "start Docker Desktop")
    return Check("Docker daemon", True, "available")


def check_services(root: Path, env: Mapping[str, str], compose_text: str) -> Check:
    services = required_services(compose_text)
    compose_file = root / "infra" / "docker-compose.yml"
    command = ["docker", "compose", "-f", str(compose_file)]
    env_file = root / ".env"
    if env_file.is_file():
        command.extend(["--env-file", str(env_file)])
    command.extend(["ps", "--status", "running", "--services"])
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=15, env=dict(env))
    except (OSError, subprocess.TimeoutExpired):
        return Check("Compose services", False, "could not be inspected", "make dev-up")
    running = set(result.stdout.split())
    missing = [name for name in services if name not in running]
    if missing:
        return Check(
            "Compose services",
            False,
            f"not running: {', '.join(missing)}",
            "make dev-up (or make test for postgres, mongo, nats only)",
        )
    return Check("Compose services", True, ", ".join(services))


def check_ports(compose_text: str) -> Check:
    closed = [
        f"{name}:{SERVICE_PORTS[name]}"
        for name in required_services(compose_text)
        if not port_open(SERVICE_PORTS[name])
    ]
    if closed:
        return Check("Service ports", False, f"closed: {', '.join(closed)}", "make dev-up")
    return Check("Service ports", True, "all required ports open")


def check_env_keys(env: Mapping[str, str]) -> Check:
    missing = [key for key in REQUIRED_ENV_KEYS if not env.get(key, "").strip()]
    if missing:
        return Check(
            "Environment keys",
            False,
            f"missing: {', '.join(missing)}",
            "cp .env.example .env, then fill the required keys",
        )
    return Check("Environment keys", True, "all required keys present")


def check_migration_head(backend_dir: Path) -> Check:
    """Confirm the version scripts have exactly one head (no DB connection)."""
    revisions: dict[str, str | None] = {}
    versions = backend_dir / "alembic" / "versions"
    if not versions.is_dir():
        return Check("Alembic head", False, "versions directory missing", "make migrate")
    for path in sorted(versions.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        # Alembic scaffolds annotated assignments: ``revision: str = "..."``.
        revision = re.search(r"^revision(?:\s*:\s*[^=\n]+)?\s*=\s*['\"]([^'\"]+)", text, re.M)
        if not revision:
            continue
        parent = re.search(
            r"^down_revision(?:\s*:\s*[^=\n]+)?\s*=\s*(?:None|['\"]([^'\"]+)['\"])",
            text,
            re.M,
        )
        revisions[revision.group(1)] = parent.group(1) if parent and parent.group(1) else None
    if not revisions:
        return Check("Alembic head", False, "no revisions found", "make migrate")
    parents = {parent for parent in revisions.values() if parent}
    heads = [revision for revision in revisions if revision not in parents]
    if len(heads) != 1:
        return Check(
            "Alembic head",
            False,
            f"expected 1 head, found {len(heads)}: {', '.join(sorted(heads))}",
            "resolve branches: cd backend && uv run alembic heads",
        )
    return Check("Alembic head", True, f"single head {heads[0]}")


def check_disk(root: Path, *, min_free_gb: float = 1.0) -> Check:
    free_gb = shutil.disk_usage(root).free / (1024**3)
    if free_gb < min_free_gb:
        return Check(
            "Disk space",
            False,
            f"{free_gb:.1f} GiB free (< {min_free_gb:.1f} GiB)",
            "free disk space before running the stack",
        )
    return Check("Disk space", True, f"{free_gb:.1f} GiB free")


def run(*, root: Path | None = None, env: Mapping[str, str] | None = None) -> int:
    """Run all checks, print one redacted report, return a process exit code."""
    root = root or Path(__file__).resolve().parents[2]
    resolved_env = load_env(root, env)
    compose_file = root / "infra" / "docker-compose.yml"
    compose_text = compose_file.read_text(encoding="utf-8") if compose_file.is_file() else ""
    checks = [
        check_docker(),
        check_services(root, resolved_env, compose_text),
        check_ports(compose_text),
        check_env_keys(resolved_env),
        check_migration_head(root / "backend"),
        check_disk(root),
    ]
    print(render_report(checks, resolved_env), end="")
    return 0 if all(check.ok for check in checks) else 1


if __name__ == "__main__":
    raise SystemExit(run())
