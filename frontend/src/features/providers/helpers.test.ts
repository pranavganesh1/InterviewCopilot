import { describe, expect, it } from "vitest";
import type { ProviderCredential, ProviderTestResult } from "../../lib/api/providers";
import {
  credentialByProvider,
  isProviderFeatureDisabled,
  providerErrorMessage,
  safeErrorLabel,
  testResultText,
} from "./helpers";

const credential = (provider: string): ProviderCredential => ({
  provider,
  key_hint: "9876",
  base_url: null,
  model_alias: null,
  enabled: true,
  created_at: null,
  updated_at: null,
});

describe("provider UI helpers", () => {
  it("detects only the feature-flag 404 as disabled", () => {
    expect(isProviderFeatureDisabled({ status: 404, code: "not_found" })).toBe(true);
    expect(isProviderFeatureDisabled({ status: 404 })).toBe(true);
    expect(
      isProviderFeatureDisabled({ status: 404, code: "credential_not_found" }),
    ).toBe(false);
    expect(isProviderFeatureDisabled({ status: 422, code: "not_found" })).toBe(false);
    expect(isProviderFeatureDisabled(null)).toBe(false);
    expect(isProviderFeatureDisabled("Not Found")).toBe(false);
  });

  it("maps envelope codes to generic messages without echoing provider text", () => {
    expect(
      providerErrorMessage(
        { status: 422, code: "invalid_key_prefix", message: "gsk_secret leaked" },
        "fallback",
      ),
    ).toBe("API key format is invalid for this provider.");
    expect(providerErrorMessage({ status: 404, code: "not_found" }, "fallback")).toBe(
      "Provider settings are not available.",
    );
    expect(providerErrorMessage({ status: 500, code: "weird_code" }, "fallback")).toBe(
      "fallback",
    );
  });

  it("reduces test labels to class names only", () => {
    expect(safeErrorLabel("AuthenticationError")).toBe("AuthenticationError");
    expect(safeErrorLabel("Invalid API key for gsk_secret1234")).toBe("ConnectionError");
    expect(safeErrorLabel(null)).toBe("ConnectionError");
  });

  it("renders test results from the safe label only", () => {
    const ok: ProviderTestResult = { provider: "groq", ok: true, error_label: null };
    const bad: ProviderTestResult = {
      provider: "groq",
      ok: false,
      error_label: "AuthenticationError",
    };
    expect(testResultText(ok)).toBe("Connection OK");
    expect(testResultText(bad)).toBe("Connection failed (AuthenticationError)");
    expect(testResultText(null)).toBe("");
  });

  it("looks up credentials by provider id", () => {
    const creds = [credential("groq"), credential("openrouter")];
    expect(credentialByProvider(creds, "openrouter")?.key_hint).toBe("9876");
    expect(credentialByProvider(creds, "nim")).toBeUndefined();
  });
});


describe("provider errors for the admin-only local provider", () => {
  it("maps the new envelope codes to generic messages", () => {
    expect(providerErrorMessage({ code: "provider_admin_only" }, "x")).toMatch(/admin/i);
    expect(providerErrorMessage({ code: "invalid_base_url" }, "x")).toMatch(/http/);
  });
});
