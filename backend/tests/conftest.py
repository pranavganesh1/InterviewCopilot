import os
import socket
from collections.abc import Sequence
from urllib.parse import urlsplit

# Tests run against a dedicated database so fixture cleanup never touches
# real data. Must be set before any app module imports config (lru_cache).
# Host port 5433 matches docker-compose (native Windows Postgres often owns :5432).
_TEST_DB_URL = "postgresql+asyncpg://interview:interview@localhost:5433/interviewcopilot_test"
_TEST_MONGO_DB = "interviewcopilot_test"
_APP_DB = "interviewcopilot"


def resolve_database_url(existing: str, task_db: str) -> str:
    """Honor IC_TEST_DB when set; otherwise force the shared test DB."""
    if task_db and task_db != _APP_DB:
        base = (existing or _TEST_DB_URL).rstrip("/")
        return base.rsplit("/", 1)[0] + "/" + task_db
    if not existing.rstrip("/").endswith(_TEST_MONGO_DB):
        return _TEST_DB_URL
    return existing


def resolve_mongo_db(existing: str, task_db: str) -> str:
    """Honor IC_TEST_MONGO_DB when set; never select the application DB."""
    if task_db and task_db != _APP_DB:
        return task_db
    if existing == _APP_DB or not existing.endswith("_test"):
        return _TEST_MONGO_DB
    return existing


os.environ["DATABASE_URL"] = resolve_database_url(
    os.environ.get("DATABASE_URL", ""), os.environ.get("IC_TEST_DB", "").strip()
)
# Mongo: force a dedicated test DB name. Never allow the application DB
# ``interviewcopilot`` (same host may hold both DBs).
os.environ["MONGO_DB"] = resolve_mongo_db(
    os.environ.get("MONGO_DB", ""), os.environ.get("IC_TEST_MONGO_DB", "").strip()
)

import pytest  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.agents import question_plan  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.sqlalchemy import SessionFactory  # noqa: E402

# Settings may have been imported elsewhere; re-read forced test env vars.
get_settings.cache_clear()

# Preflight: a clean checkout must never hang on a closed database port.
PREFLIGHT_TIMEOUT_SECONDS = 3.0


def _endpoint(label, url, default_port):
    parsed = urlsplit(url)
    port = parsed.port or default_port
    return (f"{label} (:{port})", parsed.hostname or "127.0.0.1", port)


_INFRA_ENDPOINTS = (
    _endpoint("Postgres", os.environ["DATABASE_URL"], 5433),
    _endpoint("Mongo", os.getenv("MONGO_URL", "mongodb://127.0.0.1:27018"), 27018),
)


def tcp_reachable(host: str, port: int, *, timeout: float = PREFLIGHT_TIMEOUT_SECONDS) -> bool:
    """One bounded TCP probe. Numeric host avoids DNS; the socket cannot hang."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def infra_preflight_message(unreachable: Sequence[str]) -> str:
    """Single actionable line: name the exact command that fixes the setup."""
    return (
        f"required test infrastructure unreachable: {', '.join(unreachable)}; "
        "run `make test` from the repository root to start only the required "
        "services (postgres, mongo, nats, seaweedfs) and execute the backend suite "
        "(or `make dev-up` for the full stack)"
    )


def run_preflight() -> None:
    """Pure probe: exit once, immediately, on unreachable Postgres or Mongo."""
    unreachable = [
        label
        for label, host, port in _INFRA_ENDPOINTS
        if not tcp_reachable(host, port, timeout=PREFLIGHT_TIMEOUT_SECONDS)
    ]
    if unreachable:
        pytest.exit(infra_preflight_message(unreachable), returncode=2)


@pytest.fixture(scope="session", autouse=True)
def infra_preflight(request: pytest.FixtureRequest) -> None:
    """Run the preflight once for the whole session.

    A session whose every test is marked ``pure`` never opens a database.
    Any other collection, including one mixed file, still requires Postgres
    and Mongo. The candidate database is unchanged either way.
    """
    items = request.session.items
    if items and all(item.get_closest_marker("pure") is not None for item in items):
        return
    run_preflight()


@pytest.fixture(autouse=True)
def _stub_question_plan_llm(monkeypatch):
    """M11: build_question_plan's LLM call made start_session take 137s under
    quota pressure (gateway backoff). Tests get the deterministic plan — the
    LLM path is covered by dedicated mocked tests in test_question_plan.py.
    """

    async def _stub(brief_content, n, **kwargs):
        return question_plan.deterministic_question_plan(
            brief_content,
            n,
            seed=(brief_content or {}).get("plan_seed"),
            duration_minutes=kwargs.get("duration_minutes"),
        )

    monkeypatch.setattr(
        question_plan,
        "build_question_plan",
        _stub,
    )


from app.models.feedback import FeedbackReport, ProgressionState  # noqa: E402
from app.models.interview import InterviewSession, SessionTurn  # noqa: E402
from app.models.track import InterviewBrief, Track  # noqa: E402
from app.models.user import User  # noqa: E402
from app.models.vault import VaultItem  # noqa: E402


@pytest.fixture(autouse=True)
def _no_model_guard_on_start(monkeypatch):
    """Starting an interview refuses when no model is usable (409). Most tests start
    sessions with the interviewer stubbed and no provider keys, so the guard is off by
    default; ``tests/llm_access/test_start_guard.py`` turns the real one back on."""

    async def _usable(_user_id) -> None:
        return None

    monkeypatch.setattr("app.services.interview_service._require_usable_model", _usable)


@pytest.fixture(autouse=True)
def _noop_publish_feedback_job(monkeypatch):
    """Prevent ASGITransport tests from publishing real JetStream jobs.

    Tests that need a spy can still monkeypatch either import path; this
    fixture only stops the default path from hitting the shared NATS.
    """

    async def _noop(*_args, **_kwargs):
        return None

    monkeypatch.setattr("app.services.interview_service.publish_feedback_job", _noop)
    monkeypatch.setattr("app.services.events.publish_feedback_job", _noop)
    monkeypatch.setattr("app.services.events.publish_graph_backfill", _noop)


@pytest.fixture
async def clean_users_table():
    """Remove vault items and users after a DB-touching test (test DB only)."""
    yield
    async with SessionFactory() as session:
        await session.execute(delete(FeedbackReport))
        await session.execute(delete(ProgressionState))
        await session.execute(delete(SessionTurn))
        await session.execute(delete(InterviewSession))
        await session.execute(delete(InterviewBrief))
        await session.execute(delete(Track))
        await session.execute(delete(VaultItem))
        await session.execute(delete(User))
        await session.commit()
