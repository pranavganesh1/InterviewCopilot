"""Doctor output is diagnostic only: it never discloses a secret value."""

from __future__ import annotations

from scripts.doctor import (
    REDACTED,
    REQUIRED_ENV_KEYS,
    Check,
    redact_secrets,
    render_report,
    secret_values,
)

SECRETS = {
    "JWT_SECRET": "jwt-value-only-in-env-aaa",
    "SESSION_SECRET": "session-value-only-in-env-bbb",
    "LITELLM_MASTER_KEY": "sk-master-value-only-in-env-ccc",
    "S3_SECRET_KEY": "s3-secret-value-only-in-env-ddd",
    "GOOGLE_CLIENT_SECRET": "google-secret-value-only-in-env-eee",
    "POSTGRES_PASSWORD": "pg-password-value-only-in-env-fff",
    "DATABASE_URL": "postgresql+asyncpg://interview:pg-password-value-only-in-env-fff@localhost:5433/interviewcopilot",
    "MONGO_URL": "mongodb://user:mongo-secret-value-only-in-env-ggg@localhost:27018",
    "GROQ_API_KEY": "gsk-value-only-in-env-hhh",
    "S3_ACCESS_KEY": "access-value-only-in-env-iii",
    "NATS_URL": "nats://localhost:4222",
}


def test_doctor_redacts_secrets():
    # A detail line deliberately embeds a secret: the final pass must catch it.
    checks = [
        Check("Docker", True, "available"),
        Check(
            "Postgres",
            False,
            f"no connection using {SECRETS['DATABASE_URL']}",
            "make test",
        ),
    ]

    report = render_report(checks, env=SECRETS)

    assert REDACTED in report
    assert SECRETS["DATABASE_URL"] not in report
    for key, value in SECRETS.items():
        assert key in report, f"{key} should be reported by name"
        assert value not in report, f"{key} value leaked into doctor output"
        expected = "present" if value.strip() else "missing"
        assert f"{key}: {expected}" in report
    assert "[PASS]" in report and "[FAIL]" in report
    assert "fix:" in report
    assert "Traceback" not in report


def test_doctor_reports_missing_keys_without_values():
    report = render_report([Check("Disk", True, "plenty of space")], env={})

    for key in REQUIRED_ENV_KEYS:
        assert f"{key}: missing" in report
    assert "present" not in report


def test_secret_values_cover_all_key_suffixes():
    env = {
        **SECRETS,
        "RANDOM_SERVICE_KEY": "opaque-token-value-jjj",
        "ACCESS_TOKEN": "opaque-token-value-kkk",
    }

    values = secret_values(env)

    assert "opaque-token-value-jjj" in values
    assert "opaque-token-value-kkk" in values, "every *_TOKEN value must be redacted"
    assert SECRETS["DATABASE_URL"] in values
    payload = "db=" + SECRETS["DATABASE_URL"] + " token=opaque-token-value-kkk"
    redacted = redact_secrets(payload, env)
    assert SECRETS["DATABASE_URL"] not in redacted
    assert SECRETS["POSTGRES_PASSWORD"] not in redacted
    assert "opaque-token-value-kkk" not in redacted
