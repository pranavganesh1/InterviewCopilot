from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def repo_root() -> Path:
    """Locate the checkout root by walking up to the directory containing ``.git``.

    A source-only image may not carry ``.git``; in that case fall back to the
    nearest directory with a ``pyproject.toml``. Containers receive settings
    through injected environment variables, so a missing ``.env`` is harmless.
    """
    here = Path(__file__).resolve()
    for candidate in here.parents:
        if (candidate / ".git").exists():
            return candidate
    for candidate in here.parents:
        if (candidate / "pyproject.toml").exists():
            return candidate
    raise RuntimeError(f"could not resolve repo root from {here}")


PROJECT_ROOT = repo_root()

# Values that are convenient locally but must never reach staging or prod.
_INSECURE_DEFAULTS = frozenset(
    {
        "",
        "dev-secret-change-me",
        "dev-session-secret-change-me",
        "change-me-to-a-long-random-string",
        "sk-local-master",
        "local",
        "interview",
    }
)

_PROD_REQUIRED = (
    "jwt_secret",
    "session_secret",
    "litellm_master_key",
    "database_url",
    "s3_access_key",
    "s3_secret_key",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    app_name: str = "InterviewCopilot"
    app_env: str = "local"  # local | staging | prod
    # Opt in to /docs, /redoc and /openapi.json outside local (default: off).
    enable_docs: bool = False
    log_level: str = "INFO"

    # Postgres
    # Host port 5433 — see infra/docker-compose.yml (native PG often owns 5432 on Windows).
    database_url: str = "postgresql+asyncpg://interview:interview@localhost:5433/interviewcopilot"

    # MongoDB (host port 27018 — see infra/docker-compose.yml)
    mongo_url: str = "mongodb://localhost:27018"
    mongo_db: str = "interviewcopilot"

    # NATS
    nats_url: str = "nats://localhost:4222"

    # Admin portal: comma-separated Google emails granted /admin access.
    admin_emails: str = ""

    # Auth (backend-issued JWT cookie pair)
    jwt_secret: str = "dev-secret-change-me"
    session_secret: str = "dev-session-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30
    # Google OAuth is enabled by default; staging/prod then require its credentials.
    oauth_enabled: bool = True
    google_client_id: str = ""
    google_client_secret: str = ""
    google_mobile_client_ids: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/v1/auth/google/callback"
    frontend_url: str = "http://localhost:5173"

    # LLM gateway (LiteLLM proxy)
    litellm_url: str = "http://localhost:4000"
    litellm_master_key: str = "sk-local-master"
    llm_client_timeout: int = 90
    # live calls the proxy; mock returns scripted responses and never hits the network.
    llm_mode: str = "live"
    # memory | mongo | redis. redis is deferred and raises at construction.
    cache_backend: str = "mongo"
    # Gates the provider/BYOK routes and gateway resolution (spec §10).
    provider_credentials_enabled: bool = True
    # Soft per-user cap for onboarding chat turns (rolling window).
    onboarding_chat_rpm: int = 20
    onboarding_chat_rpm_window_seconds: int = 60
    # Rate-limit configuration (Task 9). Trusted proxies may set X-Forwarded-For;
    # overrides tune policies globally or per user/IP. See app/limits/README.md.
    rate_limit_trusted_proxies: str = ""
    rate_limit_overrides: str = ""
    interview_max_turns: int = 15
    # Uncalibrated length heuristics for v1 sessions. The table in
    # interview.length_policy never exceeds interview_max_turns.
    # Confidence cutoff is logged for replay and does not choose the stop.
    interview_length_confidence_note: float = 0.70
    interview_wrap_ratio: float = 0.10
    interview_wrap_floor_minutes: float = 2
    interview_wrap_ceiling_minutes: float = 8
    interview_session_coach_budget: int = 4
    # Answers shorter than this (after strip) skip the LLM and score as none.
    eval_min_answer_chars: int = 12
    # Background catch-up for completed sessions missing a report (0 = disabled).
    feedback_catch_up_interval_seconds: int = 300
    healer_interval_s: int = 60
    healer_max_attempts: int = 5
    user_daily_budget_usd: float = 0.50
    budget_degrade_at: float = 0.8

    # S3-compatible object storage (SeaweedFS)
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "local"
    s3_secret_key: str = "local"

    # Qdrant vector store (derived data). Readiness degrades when it is down.
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str = ""
    embedding_dim: int = 768

    # Worker process. WORKER_ROLE selects a subset; blank runs every loop.
    worker_metrics_port: int = 9100
    worker_shutdown_grace_s: int = 25

    # Clients that send X-Client-Version below this receive 426. Web omits the header.
    min_client_version: str = "0.0.0"

    # Provider credentials (BYOK). In local, an empty key derives a dev key
    # from SESSION_SECRET via HKDF; staging/prod must supply a real key.
    credential_encryption_key: str = ""

    @property
    def admin_email_set(self) -> frozenset[str]:
        """Parsed, normalised set of admin emails from the ADMIN_EMAILS env var."""
        return frozenset(e.strip().lower() for e in self.admin_emails.split(",") if e.strip())

    @model_validator(mode="after")
    def _validate_secrets(self):
        """Fail fast outside local with the *names* of missing/insecure settings."""
        if self.app_env == "local":
            return self

        required = {name: getattr(self, name) for name in _PROD_REQUIRED}
        if self.oauth_enabled:
            required["google_client_id"] = self.google_client_id
            required["google_client_secret"] = self.google_client_secret
        if self.provider_credentials_enabled:
            required["credential_encryption_key"] = self.credential_encryption_key

        invalid = {
            name.upper()
            for name, value in required.items()
            if not value or value in _INSECURE_DEFAULTS
        }
        for name in ("jwt_secret", "session_secret"):
            value = required[name]
            if value and len(value) < 32:
                invalid.add(name.upper())
        if required["session_secret"] and required["session_secret"] == required["jwt_secret"]:
            invalid.add("SESSION_SECRET")
        # The dev-compose credentials embedded in the default URL are not a secret.
        if "interview:interview@" in required["database_url"]:
            invalid.add("DATABASE_URL")

        if invalid:
            raise ValueError(
                f"missing or insecure required settings for app_env={self.app_env!r}: "
                + ", ".join(sorted(invalid))
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
