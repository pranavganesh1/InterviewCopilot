/** Run stays hidden until an execution sandbox exists. */
export const RUNNER_ENABLED = false;

export { default as CodingWorkspace } from "./CodingWorkspace";
export {
  AI_REVIEWED_NOT_EXECUTED,
  CODE_EXECUTION_UNAVAILABLE_NOTE,
} from "./codingReview";
export {
  classifyQuestion,
  isCodeFriendly,
  parseProblemSections,
  resolveKind,
} from "./questionKind";
export type { DomainKindHint, QuestionKind } from "./questionKind";
export { LANGUAGE_TABS, STARTER_CODE, formatCodeAnswer } from "./templates";
export type { CodeLanguage } from "./templates";
