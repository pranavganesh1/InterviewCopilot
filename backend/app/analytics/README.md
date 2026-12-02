# analytics

## Owns

Product-quality events and the daily Postgres rollup. No answer text, resume text, or email.

## Public API

`emit`, `consume_batch`, `ensure_analytics_collection`, `rollup_day`, `quality_rows`, `rows_from_eval_reports`, `AnalyticsEvent`, `EventName`.

## Inputs

Callers pass an event name plus ids and numeric props. `emit` publishes to NATS subject `analytics.events` (stream `ANALYTICS`) and swallows transport errors. It is a no-op when the `ANALYTICS` flag is off.

## Outputs

Mongo collection `analytics_events` (time-series when the server supports it, expire after 365 days) and Postgres `analytics_daily` rows keyed by day, metric, and dimension.

## Storage

`analytics_events` in Mongo. `analytics_daily` in Postgres. This module is the only writer.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Requests succeed but no events | NATS down (`analytics_publish_failed`) or flag `ANALYTICS` |
| Rollup numbers stuck | worker role `analytics` and `rollup_day` |
| A test raises `pii_props` | props included `answer`, `text`, `resume`, `message`, or `email` |
