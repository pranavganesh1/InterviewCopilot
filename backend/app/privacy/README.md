# privacy

Owns deletion of a person or a vault item across every store.

## Public API

`delete_user_everywhere`, `delete_vault_item_everywhere`, `heal_pending_deletions`, `erase_resume_objects`.

Account deletion requires Mongo for recovery. The healer opens a storage client on retry, deletes each page under the candidate UUID prefix and verifies that the prefix is empty. A failed verification leaves the request pending. Vector storage must respond when retrieval is enabled.

## Inputs

A database session, Mongo, and the user or vault item id.

## Outputs

`DeletionReport`. A failed store is queued in Mongo `deletion_requests` for the healer.

## Storage

Postgres rows for the user, Mongo conversations and traces, Qdrant `vault_items` and `concepts`, and S3 resumes. In-progress sessions are aborted before the user row goes.

## If data remains after a delete

Look at `deletion_requests` with `status=pending`, then the incident whose module is `privacy`.
