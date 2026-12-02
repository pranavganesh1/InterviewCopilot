# revision

Owns which weak concepts come back, and on which active track.

## Public API

`next_review`, `choose_track`, `due_concepts`, `for_dashboard`, `notify_revision_due`.

## Inputs

Mastery confidence and depth after a session, plus the user's tracks.

## Outputs

`GET /api/v1/me/revision-due` items `{concept, track_id, due_at}`.

## Storage

`user_concept_mastery.next_review_at` and `revision_step`.

## If a due concept is missing

The origin track is archived and no other active track teaches that concept key. It is skipped.
