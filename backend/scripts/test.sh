#!/usr/bin/env bash
# One-command backend test harness.
#
# Starts only the compose services the backend suite needs (postgres, mongo,
# nats, SeaweedFS and optional Qdrant), waits for health with
# a bounded timeout, migrates interviewcopilot_test, then runs pytest.
#
#   KEEP_INFRA=1        leave everything running after the run
#   USE_TESTCONTAINERS=1  ephemeral Docker containers instead of compose infra
#   WAIT_TIMEOUT=180    seconds allowed for startup/health
#   PYTEST_ARGS="-k auth"  extra pytest arguments
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="$ROOT/infra/docker-compose.yml"
COMPOSE=(docker compose -f "$COMPOSE_FILE")
if [[ -f "$ROOT/.env" ]]; then
    COMPOSE+=(--env-file "$ROOT/.env")
fi
WAIT_TIMEOUT="${WAIT_TIMEOUT:-180}"
KEEP_INFRA="${KEEP_INFRA:-0}"
USE_TESTCONTAINERS="${USE_TESTCONTAINERS:-0}"
# Task-specific DBs are opt-in; the default stays the shared interviewcopilot_test.
TEST_DB="${IC_TEST_DB:-interviewcopilot_test}"
TEST_MONGO_DB="${IC_TEST_MONGO_DB:-interviewcopilot_test}"

STARTED_SERVICES=()


cleanup() {
    local rc=$?
    trap - EXIT
    if [[ "$KEEP_INFRA" != "1" ]]; then
        if (( ${#STARTED_SERVICES[@]} > 0 )); then
            "${COMPOSE[@]}" stop "${STARTED_SERVICES[@]}" >/dev/null 2>&1 || true
        fi
    fi
    exit "$rc"
}
trap cleanup EXIT

fail() {
    echo "test.sh: $*" >&2
    exit 1
}

command -v docker >/dev/null 2>&1 || fail "Docker is required. Run \`make doctor\` for remediation."
[[ -f "$COMPOSE_FILE" ]] || fail "missing $COMPOSE_FILE"

required_services() {
    local services="postgres mongo nats seaweedfs"
    if "${COMPOSE[@]}" config --services 2>/dev/null | grep -qx qdrant; then
        services="$services qdrant"
    fi
    echo "$services"
}

port_for() {
    case "$1" in
        postgres) echo 5433 ;;
        mongo) echo 27018 ;;
        nats) echo 4222 ;;
        seaweedfs) "${COMPOSE[@]}" port seaweedfs 8333 | head -1 | sed 's/.*://' ;;
        qdrant) echo 6333 ;;
    esac
}

wait_for_port() {
    local port="$1" deadline=$((SECONDS + WAIT_TIMEOUT))
    command -v nc >/dev/null 2>&1 || return 0
    while ! nc -z -w 1 127.0.0.1 "$port" >/dev/null 2>&1; do
        ((SECONDS < deadline)) || return 1
        sleep 1
    done
}

# --- compose path (default) -------------------------------------------------
start_compose_infra() {
    local services running_before svc
    services="$(required_services)"
    REQUIRED=($services)
    running_before="$("${COMPOSE[@]}" ps --status running --services 2>/dev/null | tr '\n' ' ')"
    for svc in "${REQUIRED[@]}"; do
        case " $running_before " in
            *" $svc "*) ;;
            *) STARTED_SERVICES+=("$svc") ;;
        esac
    done

    echo "test.sh: starting required services: ${REQUIRED[*]}"
    "${COMPOSE[@]}" up -d --wait --wait-timeout "$WAIT_TIMEOUT" "${REQUIRED[@]}"

    for svc in "${REQUIRED[@]}"; do
        local port
        port="$(port_for "$svc")"
        wait_for_port "$port" || fail "timed out waiting for $svc on port $port"
    done

    local pg_user pg_pass exists
    pg_user="$("${COMPOSE[@]}" exec -T postgres printenv POSTGRES_USER 2>/dev/null | tr -d '\r\n')"
    pg_user="${pg_user:-interview}"
    pg_pass="$("${COMPOSE[@]}" exec -T postgres printenv POSTGRES_PASSWORD 2>/dev/null | tr -d '\r\n')"
    pg_pass="${pg_pass:-interview}"
    exists="$("${COMPOSE[@]}" exec -T postgres psql -U "$pg_user" -d postgres -tAc \
        "SELECT 1 FROM pg_database WHERE datname='$TEST_DB'" 2>/dev/null | tr -d '[:space:]')"
    if [[ "$exists" != "1" ]]; then
        echo "test.sh: creating database $TEST_DB"
        "${COMPOSE[@]}" exec -T postgres createdb -U "$pg_user" "$TEST_DB"
    fi
    export DATABASE_URL="postgresql+asyncpg://${pg_user}:${pg_pass}@localhost:5433/${TEST_DB}"
}

if [[ "$USE_TESTCONTAINERS" == "1" ]]; then
    cd "$ROOT/backend"
    exec uv run --locked python scripts/verify.py ${PYTEST_ARGS:-}
fi
[[ "$TEST_DB" =~ ^[a-zA-Z0-9_]+_test$ && "$TEST_MONGO_DB" == "$TEST_DB" ]] ||
    fail "Use identical PostgreSQL and Mongo names ending in _test"
start_compose_infra
s3_port="$("${COMPOSE[@]}" port seaweedfs 8333 | head -1 | sed 's/.*://')"
export S3_ENDPOINT_URL="http://127.0.0.1:$s3_port"
export MONGO_DB="$TEST_MONGO_DB"
echo "test.sh: applying migrations to $TEST_DB"
(cd "$ROOT/backend" && uv run alembic upgrade head)

echo "test.sh: running backend tests"
(cd "$ROOT/backend" && uv run pytest -q ${PYTEST_ARGS:-})
