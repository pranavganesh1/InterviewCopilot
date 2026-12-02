# evals

Owns scripted-candidate checks for the explorative interviewer.

## Public API

`run_eval`, `score_turns`, `hire_calibration_accuracy`, `load_candidate`, `load_candidates`, `load_gold`.

## Inputs

An alias, a prompt profile, and a candidate YAML of six answers.

## Outputs

`EvalReport` scores. An unknown alias or profile returns that report with `errors` and zero scores.

## Storage

None. The CLI writes a JSON file. Nightly runs stay off unless `EVALS_NIGHTLY=true`.

## If a score looks wrong

Look at `_scoring.py` for the rate, then the turn trace from `run_explorative_turn`.
