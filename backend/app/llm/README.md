# llm

## Owns

How the app renders a prompt, caps daily spend, and treats candidate text as untrusted. Which provider, model and key serve a call is decided by `app.llm_access` (resolution policy) and executed by `app.gateway`.

## Public API

`app.llm.prompts` (`render_prompt`, `Profile`, ...), `app.llm.budget` (`budget_state`, `apply_budget`, `record_usage`, `BudgetExhausted`) and `app.llm.safety`. The package root exports nothing.

## Inputs

Prompt profile YAML, `PROMPT_PROFILE_<ALIAS>` overrides, the daily budget settings.

## Outputs

Rendered prompts; a budget state (`ok|degrade|exhausted`). `apply_budget(entries, "degrade")` keeps only the last entry of the caller's resolved order (the "budget fallback"); `exhausted` raises `BudgetExhausted`.

## Storage

None in this package. Cost counters land in Mongo from the budget module.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| The wrong model answers | the caller's model order and keys in `app.llm_access` (`resolve_chain`) |
| No model available (409 `llm_not_configured`) | `app.llm_access` policy; the user's keys, the admin order, `users.is_paid` |
| Calls move to the last model of the order | the daily budget state in `llm.budget` |
