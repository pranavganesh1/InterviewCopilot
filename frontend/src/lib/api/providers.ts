import { api } from "./client";

/** Provider ids from the P1 catalog — authoritative for API paths. */
export type ProviderId = "groq" | "gemini" | "openrouter" | "nim";

export interface ProviderMeta {
  id: ProviderId;
  name: string;
  defaultAlias: string;
  keyPrefix: string;
  docsUrl: string;
}

/** Mirrors the backend catalog. Never contains a key value. */
export const PROVIDERS: readonly ProviderMeta[] = [
  {
    id: "groq",
    name: "Groq",
    defaultAlias: "groq/openai/gpt-oss-120b",
    keyPrefix: "gsk_",
    docsUrl: "https://console.groq.com/keys",
  },
  {
    id: "gemini",
    name: "Google Gemini",
    defaultAlias: "gemini/gemini-flash-latest",
    keyPrefix: "AIza / AQ.",
    docsUrl: "https://aistudio.google.com/app/apikey",
  },
  {
    id: "openrouter",
    name: "OpenRouter",
    defaultAlias: "openrouter/meta-llama/llama-3.3-70b-instruct",
    keyPrefix: "sk-or-v1-",
    docsUrl: "https://openrouter.ai/keys",
  },
  {
    id: "nim",
    name: "NVIDIA NIM",
    defaultAlias: "nim/nvidia/nemotron-3.5-lightning-30b-a3b",
    keyPrefix: "nvapi-",
    docsUrl: "https://build.nvidia.com/settings/api-keys",
  },
];

/** Masked credential view — the API never sends a plaintext key. */
export interface ProviderCredential {
  provider: string;
  key_hint: string;
  model_alias: string | null;
  enabled: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface ProviderCredentialList {
  credentials: ProviderCredential[];
}

export interface ProviderUpsert {
  /** Omit to keep the saved key. */
  api_key?: string;
  model_alias?: string | null;
  enabled?: boolean;
}

/** Test accepts a supplied key or, when omitted, the stored key. */
export interface ProviderTestRequest {
  api_key?: string;
  model_alias?: string | null;
  enabled?: boolean;
}

export interface ProviderTestResult {
  provider: string;
  ok: boolean;
  error_label: string | null;
}

export interface ProviderDeleteResult {
  status: string;
}

// Admin scope — global credentials.
export const listAdminProviders = () =>
  api<ProviderCredentialList>("/admin/providers");

export const saveAdminProvider = (provider: ProviderId, body: ProviderUpsert) =>
  api<ProviderCredential>(`/admin/providers/${provider}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });

export const deleteAdminProvider = (provider: ProviderId) =>
  api<ProviderDeleteResult>(`/admin/providers/${provider}`, { method: "DELETE" });

export const testAdminProvider = (provider: ProviderId, body: ProviderTestRequest) =>
  api<ProviderTestResult>(`/admin/providers/${provider}/test`, {
    method: "POST",
    body: JSON.stringify(body),
  });

// User scope — bring your own key.
export const listMyProviders = () => api<ProviderCredentialList>("/providers/me");

export const saveMyProvider = (provider: ProviderId, body: ProviderUpsert) =>
  api<ProviderCredential>(`/providers/me/${provider}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });

export const deleteMyProvider = (provider: ProviderId) =>
  api<ProviderDeleteResult>(`/providers/me/${provider}`, { method: "DELETE" });

export const testMyProvider = (provider: ProviderId, body: ProviderTestRequest) =>
  api<ProviderTestResult>(`/providers/me/${provider}/test`, {
    method: "POST",
    body: JSON.stringify(body),
  });

export interface WebSearchSettings {
  enabled: boolean;
  url: string;
  max_results: number;
}

export interface WebSearchTestResult {
  ok: boolean;
  hits: number;
  error: string | null;
}

export const getAdminWebSearchSettings = () =>
  api<WebSearchSettings>("/admin/settings/websearch");

export const saveAdminWebSearchSettings = (body: WebSearchSettings) =>
  api<WebSearchSettings>("/admin/settings/websearch", {
    method: "PUT",
    body: JSON.stringify(body),
  });

export const testAdminWebSearchSettings = (body?: { url?: string }) =>
  api<WebSearchTestResult>("/admin/settings/websearch/test", {
    method: "POST",
    body: body ? JSON.stringify(body) : undefined,
  });
