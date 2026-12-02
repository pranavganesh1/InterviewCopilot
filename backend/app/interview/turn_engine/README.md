# interview.turn_engine

## Owns

The explorative turn: evaluate, update confidence, choose a move, and write a trace.

## Public API

`ensure_trace_indexes`, `TRACE_TTL_DAYS`. The turn functions arrive with the engine task.

## Inputs

A session, its graph, and the candidate's answer.

## Outputs

A legacy `TurnDecision` plus the move and the updated concept state.

## Storage

`interview_traces` in Mongo, unique on `(session_id, turn_index)`, TTL 180 days.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Duplicate turn traces | the unique index |
| A turn failed because Mongo was down | `write_trace` swallows the error |
