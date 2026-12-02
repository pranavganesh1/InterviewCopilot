# interview.turn_engine

## Owns

The adaptive turn engine (the sole interview engine): opening generation, answer evaluation, concept-confidence updates, guard-enforced moves (including guided `coach`), cross-session history dedupe, and trace writing.

## Public API

`start_explorative`, `decide_explorative`, `run_explorative_turn`, `build_payload`, `seed_question`, `on_session_completed`, `session_summary`, `ensure_trace_indexes`, `TRACE_TTL_DAYS`, `ExplorativeDecision`, `EngineResult`.

## Inputs

A session, its concept graph (falling back to `flat_graph_from_brief` with a graph backfill queued), cross-session history, and the candidate's answer.

## Outputs

A `TurnDecision` plus the move, target concept, and updated `concept_state`.

## Storage

`interview_traces` in Mongo, unique on `(session_id, turn_index)`, TTL 180 days.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Duplicate turn traces | the unique index |
| A turn failed because Mongo was down | `write_trace` swallows the error |
| Opening fell back to seed | `start_explorative` 12s timeout or `structured_completion` error |
