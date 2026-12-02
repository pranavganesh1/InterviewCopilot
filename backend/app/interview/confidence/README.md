# interview.confidence

## Owns

The hidden per-concept confidence update. Vague answers cannot raise depth past 1.

## Public API

`ConceptUpdate`, `ConceptEvidence`, `ConceptConfidence`, `ConfidenceParams`, `apply_update`, `apply_updates`.

## Inputs

A previous state, one update, the raw answer, and whether the turn was assisted.

## Outputs

A new state. Evidence keeps the last 6 entries. Confidence never exceeds 0.95.

## Storage

None. The session stores the serialised states.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A vague answer raised depth | `vague_depth_cap` |
| A quoted claim was ignored | the quote must appear in the answer |
