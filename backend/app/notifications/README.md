# notifications

## Owns

The call site for user-facing notices (report ready, brief ready, reminders).

## Public API

`Notification` and `notify`.

## Inputs

A `Notification` with `user_id`, `kind`, and a small `data` dict. No answer text.

## Outputs

Nothing. The current backend logs at debug and returns.

## Storage

None.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Users never see a push | this stub — delivery is not implemented yet |
| A worker raises while finishing a report | `notify` is called after a successful feedback or authoring job |
