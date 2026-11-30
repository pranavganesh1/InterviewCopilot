# app/uploads

## Owns
- Bounded reads of uploaded resume files (`read_upload_limited`).
- PDF signature validation (`validate_pdf_magic`) and the 10 MB resume limit.
- User-safe upload rejection errors with HTTP status/code metadata.

Pure module: no SQLAlchemy, Motor, httpx or LLM-gateway imports. Uploaded bytes
are never logged.

## Public API
- `MAX_RESUME_BYTES` — 10 MB ceiling (defined in `contracts.py`).
- `read_upload_limited(file, *, max_bytes=MAX_RESUME_BYTES, chunk_size=64*1024)` —
  returns at most `max_bytes`, checks a supplied Content-Length first, reads in
  bounded chunks, always closes the file, raises `UploadTooLarge` (413).
- `validate_pdf_magic(data)` — requires `b"%PDF-"`, raises
  `InvalidUploadFormat` (415).
- `UploadError` (base), `UploadTooLarge`, `InvalidUploadFormat`.

Private internals (`_guard.py` helpers, `_UploadLimits`) are not exported.

## Inputs
- A Starlette/FastAPI `UploadFile` (or compatible async reader with `headers`,
  `read(size)` and `close()`).
- Raw bytes of a resume upload; optional per-part Content-Length header.

## Outputs
- `bytes` for an accepted upload; typed exceptions carrying `status`, `code`
  and a user-safe `message` for rejections.

## Storage
- None. This module keeps no state and writes nothing to disk, S3 or a DB.

## If X breaks look at Y
- 413 responses / truncated reads: `backend/app/uploads/_guard.py` chunk loop
  and `MAX_RESUME_BYTES` in `contracts.py`.
- 415 responses for PDFs with the right Content-Type: `validate_pdf_magic` and
  its call site in `backend/app/services/resume_service.py`.
- Error envelope shape: `backend/app/core/errors.py` and the mapping in
  `backend/app/api/v1/vault.py`.
- Edge rejecting valid uploads: `frontend/nginx.conf` `client_max_body_size`.
- Tests: `backend/tests/uploads/test_guard.py`,
  `backend/tests/test_nginx_limits.py`.
