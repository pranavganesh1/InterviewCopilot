import {
  notifyAuthFailure,
  refreshAccessToken,
  shouldAttemptRefresh,
} from "../authRefresh";
import { API_BASE } from "../apiBase";

export { API_BASE };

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
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers:
      fetchOptions.body && !(fetchOptions.body instanceof FormData)
        ? { "Content-Type": "application/json", ...fetchOptions.headers }
        : fetchOptions.headers,
    ...fetchOptions,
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
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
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
        code: record.code,
        sessionId: record.session_id || record.correlation_id,
        causeCode: record.cause || record.code,
        retryAfterSeconds:
          typeof record.retry_after_seconds === "number"
            ? record.retry_after_seconds
            : undefined,
      });
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : res.statusText);
  }
  if (res.status === 204 || res.headers.get("content-length") === "0") {
    return null as T;
  }
  return res.json() as Promise<T>;
}
