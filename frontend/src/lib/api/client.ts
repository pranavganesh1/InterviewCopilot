import {
  notifyAuthFailure,
  refreshAccessToken,
  shouldAttemptRefresh,
} from "../authRefresh";
import { API_BASE } from "../apiBase";
import { CSRF_HEADER, ensureCsrfToken, isMutatingMethod, readCsrfCookie } from "./csrf";

export { API_BASE };
export { CSRF_COOKIE, CSRF_HEADER } from "./csrf";

export class ApiError extends Error {
  status: number;
  code?: string;
  sessionId?: string;
  causeCode?: string;
  retryAfterSeconds?: number;
  constructor(
    status: number,
    message: string,
    extra?: {
      code?: string;
      sessionId?: string;
      causeCode?: string;
      retryAfterSeconds?: number;
    },
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = extra?.code;
    this.sessionId = extra?.sessionId;
    this.causeCode = extra?.causeCode;
    this.retryAfterSeconds = extra?.retryAfterSeconds;
  }
}

type ApiOptions = RequestInit & { _retried?: boolean };

export async function api<T>(
  path: string,
  options: ApiOptions = {},
): Promise<T> {
  const { _retried = false, ...fetchOptions } = options;
  const headers = new Headers(fetchOptions.headers);
  const isJsonBody =
    !!fetchOptions.body && !(fetchOptions.body instanceof FormData);
  if (isJsonBody && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  // Double-submit CSRF: every cookie-authenticated mutation echoes the
  // readable ic_csrf cookie. If the browser has no cookie yet, bootstrap it
  // once via GET /auth/csrf (shared across concurrent callers) and retry the
  // mutation immediately with the header attached.
  const csrfTokenPromise = isMutatingMethod(fetchOptions.method)
    ? readCsrfCookie()
      ? undefined
      : ensureCsrfToken()
    : undefined;
  const token =
    readCsrfCookie() ?? (csrfTokenPromise ? await csrfTokenPromise : null);
  if (token && !headers.has(CSRF_HEADER)) {
    headers.set(CSRF_HEADER, token);
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...fetchOptions,
    credentials: fetchOptions.credentials ?? "include",
    headers,
  });

  if (res.status === 401 && shouldAttemptRefresh(path, _retried)) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      return api<T>(path, { ...options, _retried: true });
    }
    notifyAuthFailure();
    throw new ApiError(401, "Not signed in");
  }

  if (res.status === 401) {
    notifyAuthFailure();
    throw new ApiError(401, "Not signed in");
  }

  if (!res.ok) {
    let detail: unknown = res.statusText;
    let topLevelCode: string | undefined;
    let topLevelRetryAfter: number | undefined;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
      if (typeof body.code === "string") topLevelCode = body.code;
      if (typeof body.retry_after === "number") topLevelRetryAfter = body.retry_after;
    } catch {
      /* keep statusText */
    }
    if (detail && typeof detail === "object") {
      const record = detail as {
        message?: string;
        code?: string;
        cause?: string;
        retry_after_seconds?: number;
        session_id?: string;
        correlation_id?: string;
      };
      const message =
        record.message ||
        (typeof (detail as { detail?: string }).detail === "string"
          ? (detail as { detail: string }).detail
          : res.statusText);
      throw new ApiError(res.status, message, {
        code: record.code ?? topLevelCode,
        sessionId: record.session_id || record.correlation_id,
        causeCode: record.cause || record.code,
        retryAfterSeconds:
          typeof record.retry_after_seconds === "number"
            ? record.retry_after_seconds
            : undefined,
      });
    }
    // A bare string detail (e.g. {"detail": "turn_retryable", "retry_after": 5})
    // is itself the machine-readable code when no top-level code is sent.
    const stringCode = typeof detail === "string" ? detail : undefined;
    throw new ApiError(res.status, typeof detail === "string" ? detail : res.statusText, {
      code: topLevelCode ?? stringCode,
      causeCode: topLevelCode,
      retryAfterSeconds: topLevelRetryAfter,
    });
  }
  if (res.status === 204 || res.headers.get("content-length") === "0") {
    return null as T;
  }
  return res.json() as Promise<T>;
}
