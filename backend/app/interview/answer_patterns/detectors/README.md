# answer pattern detectors

Owns the deterministic habit rules.

## Public API

`detect_patterns`.

## Inputs

Answer text, whether the question is coding or DSA, and the coverage label.

## Outputs

The habits that fired and the habits that had an opportunity on that turn.

## Storage

None.

## If a habit looks wrong

Look at `_rules.py`. The report ORs these hits with the model's `answer_tags`.
