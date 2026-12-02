# privacy

Owns deletion of a person or a vault item across every store.

## Public API

`delete_user_everywhere`, `delete_vault_item_everywhere`, `heal_pending_deletions`.

## Inputs

A database session, Mongo, and the user or vault item id.

## Outputs

`DeletionReport`. A failed store is queued in Mongo `deletion_requests` for the healer.

## Storage

Postgres rows for the user, Mongo conversations and traces, Qdrant `vault_items` and `concepts`, and S3 resumes. In-progress sessions are aborted before the user row goes.

## If data remains after a delete

Look at `deletion_requests` with `status=pending`, then the incident whose module is `privacy`.
