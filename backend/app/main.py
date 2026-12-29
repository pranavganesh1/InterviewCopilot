import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.sessions import SessionMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from app.api.v1.admin import router as admin_router
from app.api.v1.admin_diagnostics import router as admin_diagnostics_router
from app.api.v1.admin_flags import router as admin_flags_router
from app.api.v1.admin_incidents import router as admin_incidents_router
from app.api.v1.admin_insights import router as admin_insights_router
from app.api.v1.admin_providers import router as admin_providers_router
from app.api.v1.admin_settings import router as admin_settings_router
from app.api.v1.auth import router as auth_router
from app.api.v1.deep_dive import router as deep_dive_router
from app.api.v1.dev import router as dev_router
from app.api.v1.feedback import router as feedback_router
from app.api.v1.interviews import router as interviews_router
from app.api.v1.onboarding import router as onboarding_router
from app.api.v1.providers import router as providers_router
from app.api.v1.tracks import router as tracks_router
from app.api.v1.vault import router as vault_router
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.metrics import MetricsMiddleware, metrics_payload
from app.core.middleware import (
    ClientVersionMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)
from app.core.oauth import oauth, register_google
from app.db.mongo import get_mongo_client
from app.db.s3 import RESUME_BUCKET, get_s3_client
from app.db.sqlalchemy import SessionFactory
from app.llm.budget import bind_usage_db
from app.services.events import connect_nats

log = get_logger(__name__)

# Keep readiness probes short so orchestrators are not blocked on a hung dependency.
_READYZ_TIMEOUT_S = 3.0
# Qdrant is derived data: a slow or down store must not stall or fail readiness.
_QDRANT_PROBE_TIMEOUT_S = 2.0
# These checks are reported but never flip /readyz to failing.
_DEGRADABLE_CHECKS = frozenset({"qdrant"})


def _check_error(exc: BaseException) -> str:
    """Safe check failure label — class name only, never message/URLs/secrets."""
    return f"error: {exc.__class__.__name__}"


async def _probe_postgres() -> str:
    try:
        async with asyncio.timeout(_READYZ_TIMEOUT_S):
            async with SessionFactory() as session:
                await session.execute(text("SELECT 1"))
        return "ok"
    except Exception as exc:
        log.warning("readyz_check_failed", check="postgres", error_class=exc.__class__.__name__)
        return _check_error(exc)


async def _probe_mongo(app: FastAPI) -> str:
    mongo_db = getattr(app.state, "mongo_db", None)
    if mongo_db is None:
        log.warning("readyz_check_failed", check="mongo", error_class="Unavailable")
        return "error: Unavailable"
    try:
        async with asyncio.timeout(_READYZ_TIMEOUT_S):
            await mongo_db.command("ping")
        return "ok"
    except Exception as exc:
        log.warning("readyz_check_failed", check="mongo", error_class=exc.__class__.__name__)
        return _check_error(exc)


async def _probe_nats(app: FastAPI) -> str:
    nc = getattr(app.state, "nats", None)
    if nc is not None and getattr(nc, "is_connected", False):
        return "ok"
    return "disconnected"


async def _probe_litellm(litellm_url: str) -> str:
    from app.gateway.llm import get_http_client

    try:
        async with asyncio.timeout(_READYZ_TIMEOUT_S):
            client = await get_http_client()
            resp = await client.get(
                f"{litellm_url.rstrip('/')}/health/liveliness",
                timeout=_READYZ_TIMEOUT_S,
            )
        if resp.status_code < 500:
            return "ok"
        return f"http_{resp.status_code}"
    except Exception as exc:
        log.warning("readyz_check_failed", check="litellm", error_class=exc.__class__.__name__)
        return _check_error(exc)


async def _probe_s3(app: FastAPI) -> str:
    """Lightweight bucket probe only — never create/mutate objects or buckets."""
    s3 = getattr(app.state, "s3", None)
    if s3 is None:
        log.warning("readyz_check_failed", check="s3", error_class="Unavailable")
        return "error: Unavailable"
    try:
        async with asyncio.timeout(_READYZ_TIMEOUT_S):
            await asyncio.to_thread(s3.head_bucket, Bucket=RESUME_BUCKET)
        return "ok"
    except Exception as exc:
        log.warning("readyz_check_failed", check="s3", error_class=exc.__class__.__name__)
        return _check_error(exc)


async def _probe_qdrant(url: str) -> str:
    """GET {qdrant_url}/readyz. Returns 'ok' or 'degraded: <reason>' — never raises."""
    from app.gateway.llm import get_http_client

    headers: dict[str, str] = {}
    api_key = get_settings().qdrant_api_key
    if api_key:
        headers["api-key"] = api_key
    try:
        async with asyncio.timeout(_QDRANT_PROBE_TIMEOUT_S):
            client = await get_http_client()
            resp = await client.get(
                f"{url.rstrip('/')}/readyz",
                headers=headers or None,
                timeout=_QDRANT_PROBE_TIMEOUT_S,
            )
        if resp.status_code < 500:
            return "ok"
        return f"degraded: http_{resp.status_code}"
    except Exception as exc:
        log.warning("readyz_check_failed", check="qdrant", error_class=exc.__class__.__name__)
        return f"degraded: {exc.__class__.__name__}"


async def _probe_qdrant_degradable() -> str:
    """Catch a raising probe (tests, unexpected bugs) so Qdrant cannot fail readiness."""
    try:
        return await _probe_qdrant(get_settings().qdrant_url)
    except Exception as exc:
        log.warning("readyz_check_failed", check="qdrant", error_class=exc.__class__.__name__)
        return f"degraded: {exc.__class__.__name__}"


async def collect_readyz_checks(app: FastAPI, *, litellm_url: str) -> dict[str, str]:
    """Run dependency probes concurrently; values are 'ok' or safe labels.

    Postgres, Mongo, NATS, LiteLLM and S3 are required. Qdrant is degradable.
    """
    postgres, mongo, nats, litellm, s3, qdrant = await asyncio.gather(
        _probe_postgres(),
        _probe_mongo(app),
        _probe_nats(app),
        _probe_litellm(litellm_url),
        _probe_s3(app),
        _probe_qdrant_degradable(),
    )
    return {
        "postgres": postgres,
        "mongo": mongo,
        "nats": nats,
        "litellm": litellm,
        "s3": s3,
        "qdrant": qdrant,
    }


def _required_checks_ok(checks: dict[str, str]) -> bool:
    return all(v == "ok" for k, v in checks.items() if k not in _DEGRADABLE_CHECKS)


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.gateway.llm import close_http_client, get_http_client

    app.state.mongo_client = get_mongo_client()
    app.state.mongo_db = app.state.mongo_client[get_settings().mongo_db]
    # Reuse one S3 client for readiness + request paths that opt into app.state.
    with suppress(Exception):
        app.state.s3 = get_s3_client()
    with suppress(Exception):
        # Audit #9: keep conversation lookups indexed from day one.
        await app.state.mongo_db.onboarding_conversations.create_index("user_id", unique=True)
    app.state.nats = await connect_nats()
    # Warm the shared LiteLLM HTTP client (keepalive) once at startup.
    with suppress(Exception):
        await get_http_client()
    with suppress(Exception):
        from app.retrieval import ensure_collections

        await ensure_collections()
    with suppress(Exception):
        from app.onboarding.coach_state import migrate_legacy

        await migrate_legacy(app.state.mongo_db)
    with suppress(Exception):
        from app.interview.turn_engine import ensure_trace_indexes

        await ensure_trace_indexes(app.state.mongo_db)
    yield
    log.info("api_shutdown")
    if app.state.nats is not None:
        with suppress(Exception):
            await app.state.nats.drain()
    with suppress(Exception):
        await close_http_client()
    app.state.mongo_client.close()


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging(
        log_level=settings.log_level,
        json_logs=settings.app_env != "local",
    )
    # Interactive docs are a local convenience; outside local they are only
    # enabled by an explicit ENABLE_DOCS=true opt-in.
    docs_enabled = settings.app_env.strip().lower() == "local" or settings.enable_docs
    app = FastAPI(
        title=settings.app_name,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
        lifespan=lifespan,
    )
    register_exception_handlers(app)
    register_routes(app)
    register_middleware(app)
    app.state.oauth = oauth
    register_google(oauth)
    from app.core.tracing import setup_tracing

    setup_tracing(app)
    return app


def register_routes(app: FastAPI) -> None:
    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz")
    async def readyz() -> JSONResponse:
        """Dependency probe. Qdrant is reported but never fails readiness."""
        settings = get_settings()
        checks = await collect_readyz_checks(app, litellm_url=settings.litellm_url)
        ready = _required_checks_ok(checks)
        return JSONResponse(
            {"status": "ready" if ready else "degraded", "checks": checks},
            status_code=200 if ready else 503,
        )

    @app.get("/metrics")
    def metrics():
        return metrics_payload()

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(dev_router, prefix="/api/v1")
    app.include_router(onboarding_router, prefix="/api/v1")
    app.include_router(vault_router, prefix="/api/v1")
    app.include_router(tracks_router, prefix="/api/v1")
    app.include_router(interviews_router, prefix="/api/v1")
    app.include_router(feedback_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(admin_diagnostics_router, prefix="/api/v1")
    app.include_router(admin_flags_router, prefix="/api/v1")
    app.include_router(admin_incidents_router, prefix="/api/v1")
    app.include_router(admin_insights_router, prefix="/api/v1")
    app.include_router(admin_providers_router, prefix="/api/v1")
    app.include_router(admin_settings_router, prefix="/api/v1")
    app.include_router(providers_router, prefix="/api/v1")
    app.include_router(deep_dive_router, prefix="/api/v1")


class UsageDatabaseMiddleware:
    """Share the lifespan client with nested graph tasks without buffering streams."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        db = getattr(scope["app"].state, "mongo_db", None) if scope["type"] == "http" else None
        if db is None:
            await self.app(scope, receive, send)
            return
        with bind_usage_db(db):
            await self.app(scope, receive, send)


def register_middleware(app: FastAPI) -> None:
    app.add_middleware(UsageDatabaseMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(ClientVersionMiddleware)
    app.add_middleware(MetricsMiddleware)
    # same_site=lax so the OAuth state cookie is sent on Google's top-level
    # redirect back to /auth/google/callback.
    app.add_middleware(
        SessionMiddleware,
        secret_key=get_settings().session_secret,
        same_site="lax",
        https_only=get_settings().app_env != "local",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[get_settings().frontend_url],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # Outermost layer: every response (including 404/422 and CORS preflights)
    # receives the same browser policy; HSTS depends on the environment.
    app.add_middleware(SecurityHeadersMiddleware, app_env=get_settings().app_env)


app = create_app()
