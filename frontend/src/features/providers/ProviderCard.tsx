import type { ProviderCredential, ProviderMeta } from "../../lib/api/providers";
import { credentialStatus, testResultText } from "./helpers";
import type { ProviderQueryKey, ProviderScope } from "./useProviderCredentials";
import { useProviderActions } from "./useProviderActions";

const inputClass =
  "mt-1 w-full rounded-md border border-line bg-surface px-3 py-2 text-sm text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/20";
const buttonClass =
  "rounded-md px-3 py-2 text-xs font-semibold disabled:opacity-40";

interface Props {
  scope: ProviderScope;
  provider: ProviderMeta;
  credential: ProviderCredential | undefined;
  queryKey: ProviderQueryKey;
}

export default function ProviderCard({ scope, provider, credential, queryKey }: Props) {
  const actions = useProviderActions({ scope, provider, credential, queryKey });
  const id = provider.id;

  return (
    <article
      data-testid={`provider-card-${id}`}
      className="rounded-lg border border-line bg-surface p-4"
    >
      <header className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0">
          <h3 className="text-sm font-semibold text-ink">{provider.name}</h3>
          <p className="mt-0.5 text-[11px] text-ink-faint">
            {provider.keyPrefix ? `Key prefix ${provider.keyPrefix} · ` : ""}
            <a
              href={provider.docsUrl}
              target="_blank"
              rel="noreferrer"
              className="text-accent-fg hover:underline"
            >
              {provider.id === "local" ? "About local servers ↗" : "Get a key ↗"}
            </a>
          </p>
        </div>
        <span
          data-testid={`provider-status-${id}`}
          className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-medium ${
            credential
              ? "bg-emerald-50 text-emerald-700"
              : "bg-stone-100 text-stone-500"
          }`}
        >
          {credentialStatus(credential)}
        </span>
      </header>

      {credential?.key_hint && (
        <p
          data-testid={`provider-key-hint-${id}`}
          className="mt-2 text-xs text-ink-soft"
        >
          Saved key: …{credential.key_hint}
        </p>
      )}
      {credential?.base_url && (
        <p data-testid={`provider-base-url-${id}`} className="mt-2 text-xs text-ink-soft">
          Server: {credential.base_url}
        </p>
      )}

      <form
        className="mt-3 space-y-2"
        onSubmit={(event) => {
          event.preventDefault();
          actions.save();
        }}
      >
        {id === "local" && (
          <label className="block text-xs font-medium text-ink-soft">
            Base URL
            <input
              type="url"
              value={actions.baseUrl}
              onChange={(event) => actions.setBaseUrl(event.target.value)}
              data-testid={`provider-base-url-input-${id}`}
              placeholder="http://host.docker.internal:11434/v1"
              className={inputClass}
            />
          </label>
        )}
        <label className="block text-xs font-medium text-ink-soft">
          {id === "local" ? "API key (optional)" : "API key"}
          <input
            type="password"
            autoComplete="off"
            spellCheck={false}
            value={actions.apiKey}
            onChange={(event) => actions.setApiKey(event.target.value)}
            data-testid={`provider-api-key-${id}`}
            placeholder={
              credential
                ? "Leave blank to keep saved key"
                : id === "local"
                  ? "Only if your server needs one"
                  : provider.keyPrefix
            }
            className={inputClass}
          />
        </label>
        <label className="flex items-center gap-2 text-xs font-medium text-stone-600">
          <input
            type="checkbox"
            checked={actions.enabled}
            onChange={(event) => actions.setEnabled(event.target.checked)}
            data-testid={`provider-enabled-${id}`}
            className="h-3.5 w-3.5 accent-accent"
          />
          Enabled
        </label>

        <div className="flex flex-wrap gap-2 pt-1">
          <button
            type="submit"
            disabled={actions.busy}
            data-testid={`provider-save-${id}`}
            className={`${buttonClass} bg-accent text-white hover:bg-accent-strong`}
          >
            Save
          </button>
          <button
            type="button"
            disabled={actions.busy}
            onClick={actions.test}
            data-testid={`provider-test-${id}`}
            className={`${buttonClass} border border-stone-200 text-stone-700 hover:bg-stone-50`}
          >
            Test connection
          </button>
          {credential && (
            <button
              type="button"
              disabled={actions.busy}
              onClick={actions.remove}
              data-testid={`provider-delete-${id}`}
              className={`${buttonClass} border border-red-200 text-red-600 hover:bg-red-50`}
            >
              Delete
            </button>
          )}
        </div>
      </form>

      {actions.notice && (
        <p
          role="status"
          data-testid={`provider-notice-${id}`}
          className={`mt-2 text-xs ${
            actions.notice.kind === "ok" ? "text-emerald-700" : "text-red-600"
          }`}
        >
          {actions.notice.text}
        </p>
      )}
      {actions.testResult && (
        <p
          role="status"
          data-testid={`provider-test-result-${id}`}
          className="mt-2 text-xs text-stone-600"
        >
          {testResultText(actions.testResult)}
        </p>
      )}
    </article>
  );
}
