import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  deleteAdminProvider,
  deleteMyProvider,
  saveAdminProvider,
  saveMyProvider,
  testAdminProvider,
  testMyProvider,
  type ProviderCredential,
  type ProviderMeta,
  type ProviderTestRequest,
  type ProviderTestResult,
  type ProviderUpsert,
} from "../../lib/api/providers";
import { providerErrorMessage } from "./helpers";
import type { ProviderQueryKey, ProviderScope } from "./useProviderCredentials";

interface Notice {
  kind: "ok" | "error";
  text: string;
}

interface Options {
  scope: ProviderScope;
  provider: ProviderMeta;
  credential: ProviderCredential | undefined;
  queryKey: ProviderQueryKey;
}

/**
 * Per-card form + actions. Keeping mutation state local prevents one card's
 * error from showing on another. The key input is cleared after every save.
 */
export function useProviderActions({ scope, provider, credential, queryKey }: Options) {
  const qc = useQueryClient();
  const [apiKey, setApiKey] = useState("");
  const [baseUrl, setBaseUrl] = useState(credential?.base_url ?? "");
  const [enabled, setEnabled] = useState(credential?.enabled ?? true);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [testResult, setTestResult] = useState<ProviderTestResult | null>(null);

  const refresh = () => qc.invalidateQueries({ queryKey });

  const saveMut = useMutation({
    mutationFn: (body: ProviderUpsert) =>
      scope === "admin"
        ? saveAdminProvider(provider.id, body)
        : saveMyProvider(provider.id, body),
    onSuccess: async () => {
      setApiKey("");
      setNotice({ kind: "ok", text: "Key saved." });
      await refresh();
    },
    onError: (error) =>
      setNotice({
        kind: "error",
        text: providerErrorMessage(error, "Could not save the key."),
      }),
  });

  const testMut = useMutation({
    mutationFn: (body: ProviderTestRequest) =>
      scope === "admin"
        ? testAdminProvider(provider.id, body)
        : testMyProvider(provider.id, body),
    onSuccess: (result) => setTestResult(result),
    onError: (error) => {
      setTestResult(null);
      setNotice({
        kind: "error",
        text: providerErrorMessage(error, "Connection test failed."),
      });
    },
  });

  const deleteMut = useMutation({
    mutationFn: () =>
      scope === "admin"
        ? deleteAdminProvider(provider.id)
        : deleteMyProvider(provider.id),
    onSuccess: async () => {
      setApiKey("");
      setNotice({ kind: "ok", text: "Key deleted." });
      await refresh();
    },
    onError: (error) =>
      setNotice({
        kind: "error",
        text: providerErrorMessage(error, "Could not delete the key."),
      }),
  });

  const save = () => {
    const key = apiKey.trim();
    const url = baseUrl.trim();
    if (provider.id === "local") {
      if (!url && !credential) {
        setNotice({ kind: "error", text: "Enter the base URL of your server." });
        return;
      }
    } else if (!key && !credential) {
      setNotice({ kind: "error", text: "Enter an API key to save." });
      return;
    }
    setTestResult(null);
    saveMut.mutate({
      api_key: key || undefined,
      base_url: provider.id === "local" ? url || undefined : undefined,
      enabled,
    });
  };

  const test = () => {
    const key = apiKey.trim();
    const url = baseUrl.trim();
    const body: ProviderTestRequest = {
      ...(key ? { api_key: key } : {}),
      ...(provider.id === "local" && url ? { base_url: url } : {}),
    };
    setNotice(null);
    testMut.mutate(body);
  };

  const remove = () => {
    setNotice(null);
    setTestResult(null);
    deleteMut.mutate();
  };

  return {
    apiKey,
    setApiKey,
    baseUrl,
    setBaseUrl,
    enabled,
    setEnabled,
    notice,
    testResult,
    save,
    test,
    remove,
    busy: saveMut.isPending || testMut.isPending || deleteMut.isPending,
  };
}
