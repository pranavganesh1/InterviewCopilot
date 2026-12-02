# llm.prompts

## Owns

Versioned system-prompt templates and the profile that tunes them per alias.

## Public API

`Profile`, `RenderedPrompt`, `render_prompt`, `section_text`, `attach_llm_metadata`.

## Inputs

`templates/<agent>.md` and `profiles/*.yaml`. The alias's `profile` field selects the file. `PROMPT_PROFILE_<ALIAS>` overrides it.

## Outputs

`RenderedPrompt.system` is the template section plus the profile's reminder. `prompt_version` is `agent@<template sha>+profile@version`. The default profile leaves the historical prompt text unchanged.

## Storage

None. Templates are files in the package.

## If X breaks, look at Y

| Symptom | Look at |
|---|---|
| A profile YAML typo crashes startup | it should warn and use `default` |
| The interviewer prompt changed without a template edit | `system_prompt_for_mode` still appends the persona block |
| Compact and default prompts match | the alias profile is still `default` |
