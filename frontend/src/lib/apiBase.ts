export const API_BASE = "/api/v1";

// Deployments with a separate authentication host may override the same-origin default.
export const AUTH_ORIGIN = (
  (import.meta as ImportMeta & { env?: Record<string, string | undefined> })
    .env?.VITE_AUTH_ORIGIN
)?.replace(/\/$/, "") || "";
