import { api } from "./client";

/** Provider ids from the P1 catalog — authoritative for API paths. */
export type ProviderId = "groq" | "gemini" | "openrouter" | "nim" | "local";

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
  {
    id: "local",
    name: "Local / OpenAI-compatible",
    defaultAlias: "local/llama3.1:8b",
    keyPrefix: "",
    docsUrl: "https://ollama.com",
  },
];

/** Default model id (without the provider prefix) suggested for a provider. */
export function defaultModelFor(provider: ProviderId): string {
  const alias = PROVIDERS.find((p) => p.id === provider)?.defaultAlias ?? "";
  return alias.includes("/") ? alias.slice(alias.indexOf("/") + 1) : alias;
}

/** Masked credential view — the API never sends a plaintext key. */
export interface ProviderCredential {
  provider: string;
  key_hint: string;
  base_url?: string | null;
  model_alias: string | null;
  enabled: boolean;
  created_at: string | null;
  updated_at: string | null;
}

export interface ProviderCredentialList {
  credentials: ProviderCredential[];
  /** Decided by the backend: the providers this caller may save a credential for. */
  configurable_providers?: ProviderId[];
}

export interface ProviderUpsert {
  /** Omit to keep the saved key. */
  api_key?: string;
  /** Local provider only (admin). */
  base_url?: string;
  model_alias?: string | null;
  enabled?: boolean;
}

/** Test accepts a supplied key or, when omitted, the stored key. */
export interface ProviderTestRequest {
  api_key?: string;
  base_url?: string;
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

// Model orders. Every flag here is decided by the backend; the UI only renders it.
export interface OrderEntry {
  provider: ProviderId;
  model: string;
  enabled: boolean;
}

export interface EmbeddingChoice {
  provider: ProviderId;
  model: string;
}

export interface UserOrderView {
  entries: OrderEntry[];
  uses_admin_default: boolean;
  can_use_admin: boolean;
  selectable_providers: ProviderId[];
  has_usable_model: boolean;
}

export interface ReindexState {
  status: "idle" | "pending" | "running" | "done" | "failed" | "skipped";
  target: string | null;
  stored: number;
  attempts: number;
  error: string | null;
  updated_at: string | null;
}

export interface AdminOrderView {
  entries: OrderEntry[];
  embedding: EmbeddingChoice;
  embedding_options: EmbeddingChoice[];
  reindex: ReindexState;
}

export interface OrderEntryTest {
  provider: ProviderId;
  ok: boolean;
  error: string | null;
}

export const getMyOrder = () => api<UserOrderView>("/providers/me/order");

export const saveMyOrder = (entries: OrderEntry[]) =>
  api<UserOrderView>("/providers/me/order", {
    method: "PUT",
    body: JSON.stringify({ entries }),
  });

export const testMyOrderEntry = (entry: OrderEntry) =>
  api<OrderEntryTest>("/providers/me/order/test", {
    method: "POST",
    body: JSON.stringify(entry),
  });

export const getAdminOrder = () => api<AdminOrderView>("/admin/providers/order");

export const saveAdminOrder = (entries: OrderEntry[], embedding: EmbeddingChoice) =>
  api<AdminOrderView>("/admin/providers/order", {
    method: "PUT",
    body: JSON.stringify({ entries, embedding }),
  });

export const testAdminOrderEntry = (entry: OrderEntry) =>
  api<OrderEntryTest>("/admin/providers/order/test", {
    method: "POST",
    body: JSON.stringify(entry),
  });

export const startReindex = () =>
  api<ReindexState>("/admin/providers/reindex", { method: "POST" });

export interface LlmSettings {
  free_onboarding_enabled: boolean;
}

export const getLlmSettings = () => api<LlmSettings>("/admin/settings/llm");

export const saveLlmSettings = (body: LlmSettings) =>
  api<LlmSettings>("/admin/settings/llm", {
    method: "PUT",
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
