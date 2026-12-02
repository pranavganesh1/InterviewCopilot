from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> parents[3] is the repo root (shared .env with docker-compose)
PROJECT_ROOT = Path(__file__).resolve().parents[3]

_INSECURE_DEFAULTS = {
    "",
    "dev-secret-change-me",
    "dev-session-secret-change-me",
    "change-me-to-a-long-random-string",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), extra="ignore")

    app_name: str = "InterviewCopilot"
    app_env: str = "local"  # local | staging | prod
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
    # Soft per-user cap for onboarding chat turns (rolling window).
    onboarding_chat_rpm: int = 20
    onboarding_chat_rpm_window_seconds: int = 60
    # memory | mongo | redis. redis is deferred and raises at construction.
    cache_backend: str = "mongo"
    interview_max_turns: int = 15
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
    embedding_model: str = "embedding"
    embedding_dim: int = 768

    # Worker process. WORKER_ROLE selects a subset; blank runs every loop.
    worker_metrics_port: int = 9100
    worker_shutdown_grace_s: int = 25

    # Clients that send X-Client-Version below this receive 426. Web omits the header.
    min_client_version: str = "0.0.0"

    @property
    def admin_email_set(self) -> frozenset[str]:
        """Parsed, normalised set of admin emails from the ADMIN_EMAILS env var."""
        return frozenset(e.strip().lower() for e in self.admin_emails.split(",") if e.strip())

    @model_validator(mode="after")
    def _validate_secrets(self):
        """Refuse weak/default secrets outside local development (audit #1)."""
        if self.app_env != "local":
            for name in ("jwt_secret", "session_secret"):
                value = getattr(self, name)
                if value in _INSECURE_DEFAULTS or len(value) < 32:
                    raise ValueError(
                        f"{name} must be a strong unique value (>=32 chars) "
                        f"when app_env={self.app_env!r}"
                    )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
