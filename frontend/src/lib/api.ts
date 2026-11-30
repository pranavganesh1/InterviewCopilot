// Compatibility re-export: the API client now lives under lib/api/, kept here
// so existing `from "../lib/api"` / `from "./api"` imports stay unchanged.
export * from "./api/client";
export * from "./api/types";
export * from "./api/providers";
export { API_BASE } from "./apiBase";
