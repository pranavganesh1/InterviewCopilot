import { ApiError } from "../lib/api/client";

/** The backend's code for "no usable model". The message says what to do; callers link to Profile. */
export const LLM_NOT_CONFIGURED = "llm_not_configured";

export function isLlmNotConfigured(error: unknown): error is ApiError {
  return error instanceof ApiError && error.code === LLM_NOT_CONFIGURED;
}
