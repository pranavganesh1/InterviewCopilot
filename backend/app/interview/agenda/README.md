# interview.agenda

## Owns

The soft agenda and the wrap / consecutive-turn guards.

## Public API

`Agenda`, `AgendaEntry`, `build_agenda`, `uncovered_bar`, `guard_move`, `nudges`.

## Inputs

A concept graph, weak keys, revision-due keys, and the time left.

## Outputs

A short ordered agenda and, during a turn, a possibly overridden move.

## Storage

The session's `agenda` JSON column.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Wrap is rejected late in the session | time left is still at least 20% |
| The same concept ran four turns | `max_consecutive` |
