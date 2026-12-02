import type {
  ProviderCredential,
  ProviderId,
  ProviderTestResult,
} from "../../lib/api/providers";

/** The only 404 that means "feature disabled" rather than "no credential". */
export function isProviderFeatureDisabled(error: unknown): boolean {
  if (typeof error !== "object" || error === null) return false;
  const { status, code } = error as { status?: unknown; code?: unknown };
  return status === 404 && (code === "not_found" || code === undefined);
}

const ERROR_MESSAGES: Record<string, string> = {
  unauthorized: "Please sign in again.",
  forbidden: "You do not have permission to do that.",
  not_found: "Provider settings are not available.",
  user_not_found: "User not found.",
  provider_not_found: "Unknown provider.",
  credential_not_found: "No saved key found for this provider.",
  invalid_key_prefix: "API key format is invalid for this provider.",
  validation_error: "Please check the key and base URL and try again.",
  provider_admin_only: "This provider can only be configured by an admin.",
  invalid_base_url: "Enter a base URL starting with http:// or https://.",
};

/** Map an envelope code to a generic message; never echo response text. */
export function providerErrorMessage(error: unknown, fallback: string): string {
  if (isProviderFeatureDisabled(error)) return ERROR_MESSAGES.not_found;
  if (typeof error !== "object" || error === null) return fallback;
  const { code } = error as { code?: unknown };
  if (typeof code !== "string" || !Object.hasOwn(ERROR_MESSAGES, code)) return fallback;
  return ERROR_MESSAGES[code];
}

/** Mirror the backend's class-name-only allowlist before rendering a label. */
export function safeErrorLabel(value: unknown): string {
  if (typeof value === "string" && /^[A-Za-z_][A-Za-z0-9_.]{0,63}$/.test(value)) {
    return value;
  }
  return "ConnectionError";
}

export function testResultText(result: ProviderTestResult | null): string {
  if (!result) return "";
  if (result.ok) return "Connection OK";
  return `Connection failed (${safeErrorLabel(result.error_label)})`;
}

export function credentialByProvider(
  credentials: readonly ProviderCredential[],
  provider: ProviderId,
): ProviderCredential | undefined {
  return credentials.find((credential) => credential.provider === provider);
}

export function credentialStatus(credential: ProviderCredential | undefined): string {
  if (!credential) return "Not configured";
  return credential.enabled ? "Configured" : "Disabled";
}
