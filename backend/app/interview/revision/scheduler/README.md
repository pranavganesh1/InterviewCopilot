# revision scheduler

Owns the 1, 3, 7, 14 day spacing rule.

## Public API

`next_review`, `choose_track`, `INTERVALS_DAYS`.

## Inputs

Confidence, depth, the current step, and the tracks that still teach the concept.

## Outputs

The next review time and step, or a cleared schedule when the concept is strong.

## Storage

None. `user_concept_mastery.revision_step` is written by the service.

## If a concept never comes due

Look at `next_review`. A concept is scheduled only while confidence is below 0.6 or depth is below 1.5.
