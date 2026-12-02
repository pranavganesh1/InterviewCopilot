# answer patterns

Owns cross-session answer habits.

## Public API

`detect_patterns`, `accumulate`, `habits_to_show`, `persist_session_patterns`, `habits_for_user`.

## Inputs

Answer text, coverage, and optional model `answer_tags`.

## Outputs

The top three habits with at least three opportunities, highest rate first.

## Storage

`user_answer_patterns`, one row per user and pattern.

## If the report section is empty

Look at opportunities. A habit stays hidden until it has been applicable at least three times.
