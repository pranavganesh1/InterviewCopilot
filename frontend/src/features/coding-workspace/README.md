# coding-workspace

Owns the interview code editor, starter templates, question-kind detection, and the static-review copy.

## Public API

`CodingWorkspace`, `resolveKind`, `classifyQuestion`, `isCodeFriendly`, `parseProblemSections`, `formatCodeAnswer`, `LANGUAGE_TABS`, `STARTER_CODE`, `AI_REVIEWED_NOT_EXECUTED`, `CODE_EXECUTION_UNAVAILABLE_NOTE`, `RUNNER_ENABLED`.

## If the editor breaks

Look at `CodingWorkspace.tsx` and the Monaco language ids in `templates.ts`. Kind mistakes live in `questionKind.ts`.

## Future hooks

`RUNNER_ENABLED` is `false`. The run button slot stays unrendered. A diagram slot can later attach a `DiagramArtifact` beside the editor. No code is executed.
