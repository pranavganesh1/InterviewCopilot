"""Portable test stack. Run with uv run --locked python scripts/verify.py from backend."""

import os
import subprocess
import sys
import uuid
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
STACK = BACKEND.parent / "infra" / "docker-compose.test.yml"
DATABASE = "interviewcopilot_tester_test"


def rehearse_restore(compose: list[str]) -> None:
    """Round-trip the migrated disposable database into a separate empty database."""
    prefix = [*compose, "exec", "-T", "postgres"]
    target = "ic_restore_test"

    def sql(database: str, statement: str) -> str:
        return subprocess.check_output(
            [*prefix, "psql", "-U", "interview", "-d", database, "-At", "-c", statement],
            text=True,
        )

    sql(DATABASE, "CREATE TABLE restore_probe AS SELECT 57 AS marker")
    sql(DATABASE, f"CREATE DATABASE {target}")
    archive = "/tmp/verification.dump"
    subprocess.run(
        [*prefix, "pg_dump", "-U", "interview", "-Fc", "-f", archive, DATABASE], check=True
    )
    subprocess.run(
        [*prefix, "pg_restore", "-U", "interview", "-e", "-d", target, archive], check=True
    )
    for query in (
        "SELECT marker FROM restore_probe",
        "SELECT version_num FROM alembic_version ORDER BY 1",
        "SELECT table_name, column_name, data_type FROM information_schema.columns "
        "WHERE table_schema='public' ORDER BY 1,2",
    ):
        original = sql(DATABASE, query)
        if not original.strip() or original != sql(target, query):
            raise RuntimeError(f"Restore mismatch for {query}")
    print("RESTORE passed for migration version, public columns and synthetic marker")


def main(args: list[str]) -> int:
    project = f"ic-verify-{uuid.uuid4().hex}"
    compose = ["docker", "compose", "-p", project, "-f", str(STACK)]

    def address(service, port):
        binding = subprocess.check_output([*compose, "port", service, str(port)], text=True).strip()
        host, number = binding.rsplit(":", 1)
        if host != "127.0.0.1" or not 0 < int(number) < 65536:
            raise ValueError(f"Expected a loopback port for {service}")
        return binding

    try:
        subprocess.run([*compose, "up", "-d", "--wait", "--wait-timeout", "180"], check=True)
        pg = address("postgres", 5432)
        env = dict(
            os.environ,
            IC_TEST_DB=DATABASE,
            IC_TEST_MONGO_DB=DATABASE,
            DATABASE_URL=f"postgresql+asyncpg://interview:interview@{pg}/{DATABASE}",
            MONGO_URL=f"mongodb://{address('mongo', 27017)}",
            MONGO_DB=DATABASE,
            NATS_URL=f"nats://{address('nats', 4222)}",
            S3_ENDPOINT_URL=f"http://{address('seaweedfs', 8333)}",
            S3_ACCESS_KEY="local",
            S3_SECRET_KEY="local",
            RUN_LIVE_EVAL="0",
            LITELLM_BASE_URL="http://127.0.0.1:1",
        )
        python = [sys.executable, "-m"]
        subprocess.run([*python, "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        if args == ["--rehearse-restore"]:
            rehearse_restore(compose)
            return 0
        return subprocess.run(
            [*python, "pytest", "-q", *args, "-m", "not live and not qdrant"],
            cwd=BACKEND,
            env=env,
        ).returncode
    finally:
        subprocess.run([*compose, "down", "--volumes"], check=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
