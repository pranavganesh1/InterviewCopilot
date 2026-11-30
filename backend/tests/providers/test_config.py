"""Config contract: credential key + feature flag, prod fail-fast when enabled."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _prod_kwargs(**overrides):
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
        "credential_encryption_key": "c" * 48,
        "provider_credentials_enabled": True,
    }
    values.update(overrides)
    return values


def test_defaults(monkeypatch):
    monkeypatch.setenv("CREDENTIAL_ENCRYPTION_KEY", "")
    settings = Settings(app_env="local")
    assert settings.provider_credentials_enabled is True
    assert settings.credential_encryption_key == ""


def test_flag_can_be_disabled_from_env(monkeypatch):
    monkeypatch.setenv("PROVIDER_CREDENTIALS_ENABLED", "false")
    assert Settings(app_env="local").provider_credentials_enabled is False


def test_key_can_be_set_from_env(monkeypatch):
    monkeypatch.setenv("CREDENTIAL_ENCRYPTION_KEY", "env-key-value")
    assert Settings(app_env="local").credential_encryption_key == "env-key-value"


def test_prod_requires_credential_key_when_flag_on(monkeypatch):
    monkeypatch.setenv("CREDENTIAL_ENCRYPTION_KEY", "")
    kwargs = _prod_kwargs()
    del kwargs["credential_encryption_key"]
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "CREDENTIAL_ENCRYPTION_KEY" in str(exc.value.errors()[0]["msg"])


def test_prod_rejects_insecure_credential_key():
    with pytest.raises(ValidationError) as exc:
        Settings(**_prod_kwargs(credential_encryption_key="local"))
    assert "CREDENTIAL_ENCRYPTION_KEY" in str(exc.value.errors()[0]["msg"])


def test_prod_accepts_strong_credential_key():
    settings = Settings(**_prod_kwargs())
    assert settings.app_env == "prod"
    assert settings.provider_credentials_enabled is True
    assert settings.credential_encryption_key == "c" * 48


def test_prod_flag_off_allows_missing_credential_key():
    settings = Settings(
        **_prod_kwargs(credential_encryption_key="", provider_credentials_enabled=False)
    )
    assert settings.app_env == "prod"
    assert settings.provider_credentials_enabled is False


def test_existing_prod_validation_is_unchanged():
    kwargs = _prod_kwargs()
    del kwargs["jwt_secret"]
    with pytest.raises(ValidationError) as exc:
        Settings(**kwargs)
    assert "JWT_SECRET" in str(exc.value.errors()[0]["msg"])
