import { API_BASE } from "../apiBase";

/** Name of the readable double-submit cookie issued by GET /auth/csrf. */
export const CSRF_COOKIE = "ic_csrf";
export const CSRF_HEADER = "X-CSRF-Token";

const MUTATING_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);

export function isMutatingMethod(method: string | undefined): boolean {
  return MUTATING_METHODS.has((method || "GET").toUpperCase());
}

/** Read a non-HttpOnly browser cookie; SSR/test environments have none. */
export function readCsrfCookie(): string | null {
  if (typeof document === "undefined") return null;
  const prefix = `${CSRF_COOKIE}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      const value = trimmed.slice(prefix.length);
      try {
        return decodeURIComponent(value);
      } catch {
        return value;
      }
    }
  }
  return null;
}

let csrfFetchInFlight: Promise<string | null> | null = null;

/**
 * Fetch a CSRF cookie once when absent, sharing one request across concurrent
 * callers. Returns the token from the cookie jar (never stored in JS state).
 */
export function ensureCsrfToken(fetchImpl: typeof fetch = fetch): Promise<string | null> {
  const existing = readCsrfCookie();
  if (existing) return Promise.resolve(existing);
  if (csrfFetchInFlight) return csrfFetchInFlight;
  csrfFetchInFlight = (async () => {
    try {
      const res = await fetchImpl(`${API_BASE}/auth/csrf`, {
        method: "GET",
        credentials: "include",
      });
      return res.ok ? readCsrfCookie() : null;
    } catch {
      return null;
    } finally {
      csrfFetchInFlight = null;
    }
  })();
  return csrfFetchInFlight;
}

/** Test-only reset for the shared in-flight bootstrap promise. */
export function _resetCsrfStateForTests(): void {
  csrfFetchInFlight = null;
}
