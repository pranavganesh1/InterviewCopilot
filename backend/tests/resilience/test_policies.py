import os

from app.resilience import POLICIES, Phase, policy_for


def test_env_override_policy(monkeypatch):
    base = POLICIES[Phase.INTERVIEW_TURN]
    assert base.max_attempts == 3
    assert base.base_delay_s == 0.4
    assert base.max_delay_s == 2.0
    assert base.total_budget_s == 8.0

    background = POLICIES[Phase.BRIEF_AUTHORING]
    assert background.max_attempts == 5
    assert background.base_delay_s == 2
    assert background.max_delay_s == 60
    assert background.total_budget_s == 600

    infra = POLICIES[Phase.DB_WRITE]
    assert infra.max_attempts == 4
    assert infra.base_delay_s == 0.2
    assert infra.max_delay_s == 5
    assert infra.total_budget_s == 20

    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS", "7")
    monkeypatch.setenv("RESILIENCE_INTERVIEW_TURN_TOTAL_BUDGET_S", "3.5")
    overridden = policy_for(Phase.INTERVIEW_TURN)
    assert overridden.max_attempts == 7
    assert overridden.total_budget_s == 3.5
    assert POLICIES[Phase.INTERVIEW_TURN].max_attempts == 3
    assert "RESILIENCE_INTERVIEW_TURN_MAX_ATTEMPTS" in os.environ
