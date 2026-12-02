import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getAdminWebSearchSettings,
  saveAdminWebSearchSettings,
  testAdminWebSearchSettings,
  type WebSearchSettings,
  type WebSearchTestResult,
} from "../../lib/api/providers";

const DEFAULT_SETTINGS: WebSearchSettings = {
  enabled: true,
  url: "http://searxng:8080",
  max_results: 5,
};

const inputClass =
  "mt-1 w-full rounded-md border border-stone-200 bg-surface px-3 py-2 text-sm text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/20";

export default function WebSearchSettingsCard() {
  const qc = useQueryClient();
  const query = useQuery({
    queryKey: ["admin-websearch-settings"],
    queryFn: getAdminWebSearchSettings,
    retry: false,
  });

  const [draft, setDraft] = useState<WebSearchSettings | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<WebSearchTestResult | null>(null);

  const current = draft ?? query.data ?? DEFAULT_SETTINGS;

  const saveMutation = useMutation({
    mutationFn: (payload: WebSearchSettings) => saveAdminWebSearchSettings(payload),
    onSuccess: (saved) => {
      qc.setQueryData(["admin-websearch-settings"], saved);
      setDraft(null);
      setNotice("Saved web search settings.");
    },
    onError: (err) => {
      setNotice(err instanceof Error ? err.message : "Failed to save settings.");
    },
  });

  const testMutation = useMutation({
    mutationFn: () => testAdminWebSearchSettings({ url: current.url }),
    onSuccess: (result) => setTestResult(result),
    onError: (err) =>
      setTestResult({
        ok: false,
        hits: 0,
        error: err instanceof Error ? err.message : "Error",
      }),
  });

  return (
    <section
      data-testid="websearch-settings"
      className="rounded-lg border border-stone-200 bg-surface p-4 space-y-4"
    >
      <div>
        <h2 className="text-base font-semibold text-ink">Web search</h2>
        <p className="mt-0.5 text-xs text-stone-500">
          Self-hosted SearXNG grounding for track creation, concept probes, and reports.
        </p>
      </div>

      <form
        className="space-y-3"
        onSubmit={(event) => {
          event.preventDefault();
          setNotice(null);
          saveMutation.mutate({
            enabled: current.enabled,
            url: current.url.trim(),
            max_results: Number(current.max_results),
          });
        }}
      >
        <label className="flex items-center gap-2 text-sm text-ink">
          <input
            type="checkbox"
            checked={current.enabled}
            onChange={(event) => setDraft({ ...current, enabled: event.target.checked })}
            data-testid="websearch-enabled"
            className="h-4 w-4 rounded border-stone-300 accent-accent"
          />
          <span>Enabled</span>
        </label>

        <div className="grid gap-3 sm:grid-cols-3">
          <label className="block text-xs font-medium text-stone-500 sm:col-span-2">
            SearXNG URL
            <input
              type="url"
              value={current.url}
              onChange={(event) => setDraft({ ...current, url: event.target.value })}
              data-testid="websearch-url"
              placeholder="http://searxng:8080"
              className={inputClass}
            />
          </label>
          <label className="block text-xs font-medium text-stone-500">
            Max results (1–10)
            <input
              type="number"
              min={1}
              max={10}
              value={current.max_results}
              onChange={(event) =>
                setDraft({ ...current, max_results: Number(event.target.value) })
              }
              data-testid="websearch-max-results"
              className={inputClass}
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="submit"
            disabled={saveMutation.isPending}
            data-testid="websearch-save"
            className="rounded-md bg-accent px-3 py-2 text-xs font-semibold text-white hover:bg-accent-strong disabled:opacity-40"
          >
            {saveMutation.isPending ? "Saving…" : "Save"}
          </button>
          <button
            type="button"
            disabled={testMutation.isPending}
            onClick={() => {
              setTestResult(null);
              testMutation.mutate();
            }}
            data-testid="websearch-test"
            className="rounded-md border border-stone-200 bg-surface px-3 py-2 text-xs font-semibold text-accent-fg hover:border-accent disabled:opacity-40"
          >
            {testMutation.isPending ? "Testing…" : "Test"}
          </button>
          {notice && (
            <span data-testid="websearch-notice" className="text-xs text-accent-ink">
              {notice}
            </span>
          )}
          {testResult && (
            <span
              data-testid="websearch-test-result"
              className={`text-xs ${testResult.ok ? "text-emerald-600" : "text-red-600"}`}
            >
              {testResult.ok
                ? `OK (${testResult.hits} hits)`
                : `Failed: ${testResult.error ?? "Unavailable"}`}
            </span>
          )}
        </div>
      </form>
    </section>
  );
}
