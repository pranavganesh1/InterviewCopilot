from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import PROJECT_ROOT, Settings, get_settings, repo_root

_REPO_ROOT = Path(__file__).resolve().parents[2]


def _error_message(exc: ValidationError) -> str:
    """Our validator's message only; str(ValidationError) also echoes input values."""
    return str(exc.errors()[0]["msg"])


def _prod_kwargs(**overrides):
    """A complete, valid production settings payload; override one field to break it."""
    values = {
        "app_env": "prod",
        "jwt_secret": "j" * 48,
        "session_secret": "s" * 48,
        "litellm_master_key": "sk-prod-" + "m" * 40,
        "database_url": "postgresql+asyncpg://prod:strongpassword@db:5432/interviewcopilot",
        "s3_access_key": "AKIA" + "a" * 40,
        "s3_secret_key": "x" * 48,
        "google_client_id": "client-" + "c" * 40,
        "google_client_secret": "g" * 48,
        # New provider-credential requirement (flag defaults to on in prod).
        "credential_encryption_key": "c" * 48,
    }
    values.update(overrides)
    return values


def test_settings_load_from_root_env():
    settings = get_settings()
    assert settings.database_url.startswith("postgresql+asyncpg://")
    # Under pytest, conftest forces a dedicated *_test DB (the default is
    # interviewcopilot_test; agents may set IC_TEST_DB for isolation).
    assert Settings.model_fields["mongo_db"].default == "interviewcopilot"
    assert settings.mongo_db.endswith("_test")
    assert settings.database_url.rstrip("/").endswith(settings.mongo_db)
    assert settings.litellm_url == "http://localhost:4000"
    # Worktrees/copies can have any directory name; the resolver must point at
    # the checkout root that owns these sources.
    assert PROJECT_ROOT == _REPO_ROOT


def test_env_example_has_no_duplicate_keys():
    keys = []
    for line in (_REPO_ROOT / ".env.example").read_text().splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        keys.append(stripped.split("=", 1)[0].strip())
    assert len(keys) == len(set(keys)), f"duplicate keys in .env.example: {keys}"


def test_prod_requires_session_secret():
    kwargs = _prod_kwargs()
    del kwargs["session_secret"]
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "SESSION_SECRET" in _error_message(exc.value)


def test_prod_rejects_insecure_defaults():
    insecure = {
        "jwt_secret": "dev-secret-change-me",
        "session_secret": "dev-session-secret-change-me",
        "litellm_master_key": "sk-local-master",
        "database_url": "postgresql+asyncpg://interview:interview@localhost:5433/interviewcopilot",
        "s3_access_key": "local",
        "s3_secret_key": "local",
    }
    for field, value in insecure.items():
        with pytest.raises(ValidationError) as exc:
            Settings(**_prod_kwargs(**{field: value}))
        # Error text lists key names only, never the offending value.
        assert field.upper() in _error_message(exc.value)
        assert value not in _error_message(exc.value)


def test_prod_rejects_short_jwt_secret():
    with pytest.raises(ValidationError) as exc:
        Settings(**_prod_kwargs(jwt_secret="short"))
    assert "JWT_SECRET" in _error_message(exc.value)


def test_prod_accepts_strong_secrets():
    # Setup now supplies every newly-required production key; the assertion
    # (strong secrets are accepted) is unchanged.
    s = Settings(**_prod_kwargs())
    assert s.app_env == "prod"


def test_prod_requires_oauth_keys_when_oauth_enabled():
    kwargs = _prod_kwargs(google_client_secret="")
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "GOOGLE_CLIENT_SECRET" in _error_message(exc.value)


def test_prod_session_secret_must_differ_from_jwt_secret():
    with pytest.raises(ValidationError) as exc:
        Settings(**_prod_kwargs(session_secret="j" * 48))
    assert "SESSION_SECRET" in _error_message(exc.value)


def test_local_defaults_still_work():
    s = Settings(app_env="local")
    assert s.jwt_secret
    assert s.session_secret
    assert s.litellm_url == "http://localhost:4000"


def test_repo_root_resolution():
    assert callable(repo_root)
    assert repo_root() == PROJECT_ROOT
    # Worktrees/copies can have any directory name; the resolver must find the
    # checkout that owns the source, not depend on a particular folder name.
    assert (repo_root() / ".git").exists()


def test_compose_database_url_uses_postgres_password():
    compose = (_REPO_ROOT / "infra" / "docker-compose.yml").read_text()
    db_urls = [line for line in compose.splitlines() if "DATABASE_URL:" in line]
    assert db_urls, "no DATABASE_URL entries found in compose"
    for line in db_urls:
        assert "${POSTGRES_USER" in line, line
        assert "${POSTGRES_PASSWORD" in line, line
    assert "interview:interview" not in compose
