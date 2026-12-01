# onboarding.coach_state

## Owns

The coach's memory for one onboarding conversation: topic, lock, asked questions, and confirmed facts.

## Public API

`get`, `set_context`, `merge`, `delete_for_conversation`, `delete_for_user`, `migrate_legacy`, `guard_coach_reply`.

## Inputs

A Mongo database, `user_id`, and an optional `conversation_id`. When the id is omitted, the user's active conversation is used.

## Outputs

A normalized context dict. A missing row is the empty context, not an error.

## Storage

Mongo collection `coach_contexts`, unique on `(user_id, conversation_id)`. `migrate_legacy` copies a legacy `coach_context` field off `onboarding_conversations` once, then records `migrations` document `coach_context_v2`.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A new chat still shows the previous topic | `start_new_conversation` did not call `set_context` for the new id |
| Switching chats shows an empty coach | the old id has no `coach_contexts` row; migration may not have run |
| Duplicate key on write | two writes raced before the unique index existed |
| The coach repeats itself or asks about a locked topic | `guard_coach_reply` reason in the `coach_reply_guard` log |
