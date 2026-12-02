# interview.hire_signal

## Owns

The code-only hire verdict. It never calls a model and never reaches a candidate.

## Public API

`BarResult`, `HireSignal`, `HireThresholds`, `compute`.

## Inputs

A concept graph and the session's confidence states.

## Outputs

A verdict, score, and bar coverage. Dynamic nodes and `bar_depth` 0 are beyond the bar.

## Storage

The session's admin-only `hire_signal` column. Feedback reports do not read it.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A flat graph says hire | `graph.is_flat` forces insufficient evidence |
| Sliding window changed the score | beyond-bar rows are excluded from the sums |
