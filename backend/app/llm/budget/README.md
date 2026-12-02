# llm.budget

## Owns

The per-user daily LLM spend cap.

## Public API

`BudgetExhausted`, `budget_state`, `apply_budget`, `record_usage`, `cheapest_alias`, `open_budget_incident`.

## Inputs

Mongo `usage_daily` and settings `user_daily_budget_usd` (0.50) and `budget_degrade_at` (0.8).

## Outputs

`ok`, `degrade`, or `exhausted`. Degrade keeps cheap and local aliases. Exhausted raises for new sessions and onboarding chats. An interview already in progress uses the cheapest alias instead of stopping.

## Storage

Mongo `usage_daily` documents `{user_id, day, tokens_in, tokens_out, cost_usd}`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A live interview returns 429 | it should not; only new sessions and new onboarding chats do |
| Spend never degrades | `record_usage` did not get a user id on the call |
| The admin banner shows a budget incident | that is expected while the user is over 80% |
