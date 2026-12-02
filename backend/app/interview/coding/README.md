# interview.coding

Owns question-kind classification, the static coding-review rubric, the five-level assistance ladder, starter templates, and the disabled code runner.

## Public API

`classify_question_kind`, `is_coding_question`, `coding_review_rules`, `normalize_complexity`, `coding_assist_level_spec`, `template_for`, `NoopRunner`, `DiagramArtifact`.

## Inputs

Question text, optional `question_type`, optional domain profile.

## Outputs

A kind (`coding`, `code_read`, `conceptual`, `other`), rubric text, a Big-O string, or a refusal from `NoopRunner`.

## Storage

None. Diagrams and code live on `session_turns.question_assets` / `answer_assets`.

## If classification or the review label looks wrong

Look at `_kind.py` and `_review.py`. The old names in `app.agents.assistance` and `app.agents.question_quality` re-export this package.
