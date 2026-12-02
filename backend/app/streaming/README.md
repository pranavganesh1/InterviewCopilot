# streaming

Owns the SSE framing for interview turns and onboarding chat.

## Public API

`turn_events`, `encode`, `error_event`, `question_text`.

## Inputs

The JSON the non-stream endpoint would have returned.

## Outputs

`status`, then `token` slices of the question or reply, then one `final` event with that same JSON.

## Storage

None. The turn is committed before the first byte.

## If the client sees a half answer

Look at the route that calls `submit_answer` or `chat` before `turn_events`. A disconnect after that commit is healed by `GET /sessions/{id}/state`.
