# onboarding.deep_dive

## Owns

Which resume items still need a story, which facet to ask next, and the saved run.

## Public API

`Facet`, `FACET_ORDER`, `DeepDiveItem`, `DeepDiveRun`, `build_plan`, `next_question_target`, `get_active`, `save`, `supersede_active`, `mark_prompt_dismissed`, `prompt_state`, `set_latest_resume`.

## Inputs

Vault item dicts. Major categories already used by the vault are `project` and `internship` (`ITEM_CATEGORIES` in `agents/onboarding.py`). `experience` and `work` are accepted for the same slot when a resume uses those words. Recency is `details.end_date`, then `updated_at`.

## Outputs

A plan of at most 6 items, most recent first, or general mode when none qualify. `next_question_target` returns the next missing facet and marks an item done after one filled facet and either two asks or no gaps left.

## Storage

Mongo `deep_dive_runs`, indexed by `(user_id, status)`. Mongo `deep_dive_prompts` remembers the latest resume and whether the dashboard card was dismissed.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| Deep-dive questions repeat | `_plan.next_question_target` |
| Extraction is empty | template `deep_dive.md` and `_turn.py` |
| Vault not updated | `_apply.py` |
| The dashboard card stays hidden after a new resume | `set_latest_resume` was not called with the new id |
| A run is still active after a new upload | `supersede_active` |
