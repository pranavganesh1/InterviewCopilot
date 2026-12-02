# llm.safety

## Owns

Delimiting candidate text and refusing unevidenced high coverage.

## Public API

`wrap_untrusted`, `looks_like_injection`, `cap_unsupported_coverage`, `UNTRUSTED_RULE`.

## Inputs

Candidate answers, resume text, and an `AnswerEvaluation`.

## Outputs

Wrapped text, a boolean injection flag, and a coverage label that is at most one step lower when no strength quotes the answer.

## Storage

None. An injection match emits `integrity_signal`. It does not block the turn.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Excellent coverage survived an injection answer | the strength did not need a 6-word quote, or `apply_local_policy` did not see `last_answer` |
| The model followed text inside the answer | the payload key was not wrapped |
