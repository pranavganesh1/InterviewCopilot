import { ApiError } from "./api";

export function isTurnRetryable(err: unknown): err is ApiError {
  return (
    err instanceof ApiError &&
    err.status === 503 &&
    (err.message === "turn_retryable" || err.code === "turn_retryable")
  );
}

/** Two automatic retries after the first 503, then the caller shows a manual retry. */
export async function withTurnRetry<T>(
  run: () => Promise<T>,
  onWaiting: () => void,
): Promise<T> {
  let last: unknown;
  for (let attempt = 0; attempt < 3; attempt += 1) {
    try {
      return await run();
    } catch (err) {
      last = err;
      if (!isTurnRetryable(err) || attempt === 2) throw err;
      onWaiting();
      const seconds = err.retryAfterSeconds ?? 0;
      if (seconds > 0) {
        await new Promise((resolve) => setTimeout(resolve, seconds * 1000));
      }
    }
  }
  throw last;
}
