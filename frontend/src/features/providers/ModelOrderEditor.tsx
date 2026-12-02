import { PROVIDERS, type AdminOrderView, type ProviderId, type UserOrderView } from "../../lib/api/providers";
import { safeErrorLabel } from "./helpers";
import { modelSuggestions, newRow, providerName, hasBlankModel } from "./orderRows";
import { useModelOrder } from "./useModelOrder";
import { useProviderCredentials, type ProviderScope } from "./useProviderCredentials";

const fieldClass =
  "rounded-md border border-line bg-surface px-2 py-1.5 text-sm text-ink outline-none focus:border-accent focus:ring-2 focus:ring-accent/20";
const smallButton =
  "rounded-md border border-line bg-surface px-2 py-1 text-xs font-semibold text-ink-soft hover:bg-accent-soft disabled:opacity-40";

/** Providers an admin order may use: every catalog provider the backend lets admins configure. */
function adminProviderIds(configurable: ProviderId[] | undefined): ProviderId[] {
  return configurable ?? PROVIDERS.map((p) => p.id);
}

export default function ModelOrderEditor({ scope }: { scope: ProviderScope }) {
  const order = useModelOrder(scope);
  const creds = useProviderCredentials(scope);
  if (order.featureDisabled || order.query.isError) return null;
  if (!order.view) return <p className="text-sm text-ink-soft">Loading model order…</p>;

  const isAdmin = scope === "admin";
  const user = isAdmin ? null : (order.view as UserOrderView);
  const admin = isAdmin ? (order.view as AdminOrderView) : null;
  const selectable: ProviderId[] = user
    ? user.selectable_providers
    : adminProviderIds(creds.list.data?.configurable_providers);
  const savedProviders = new Set((creds.list.data?.credentials ?? []).map((c) => c.provider));
  // "No key": the user's backend-decided list for users; saved admin credentials for admins.
  const hasKey = (provider: ProviderId) =>
    user ? user.selectable_providers.includes(provider) : savedProviders.has(provider);
  const suggestions = modelSuggestions();
  const reindex = admin?.reindex;

  return (
    <section data-testid={`model-order-${scope}`} className="space-y-3">
      <div>
        <h3 className="text-sm font-semibold text-ink">Model order</h3>
        <p className="mt-1 text-xs text-ink-soft">
          Models are tried top to bottom; the next one is used when a model fails.
        </p>
      </div>

      {user?.can_use_admin && (
        <p
          data-testid="order-admin-banner"
          className="rounded-md bg-accent-soft px-3 py-2 text-xs font-medium text-accent-ink"
        >
          Using models provided by your admin
        </p>
      )}
      {user?.can_use_admin && user.uses_admin_default && (
        <p data-testid="order-admin-default" className="text-xs text-ink-soft">
          You have no personal order, so the admin default order is used.
        </p>
      )}
      {user && !user.can_use_admin && order.rows.length === 0 && (
        <p data-testid="order-empty" className="text-sm text-ink-soft">
          Add a key and a model to start interviewing
        </p>
      )}
      {user && !user.has_usable_model && (
        <p
          role="status"
          data-testid="order-unusable"
          className="text-xs font-medium text-amber-700"
        >
          No model is usable yet: save a key, then add a model for it.
        </p>
      )}

      <ul data-testid="order-rows" className="space-y-2">
        {order.rows.map((row, index) => {
          const keyed = hasKey(row.provider);
          const result = order.tests[row.key];
          const options = selectable.includes(row.provider)
            ? selectable
            : [row.provider, ...selectable];
          return (
            <li
              key={row.key}
              data-testid="order-row"
              className="flex flex-wrap items-center gap-2 rounded-lg border border-line bg-surface p-2"
            >
              <span className="w-5 text-center text-xs text-ink-faint">{index + 1}</span>
              <select
                aria-label={`Provider for model ${index + 1}`}
                data-testid={`order-provider-${index}`}
                value={row.provider}
                onChange={(event) => order.edit(row.key, { provider: event.target.value as ProviderId })}
                className={fieldClass}
              >
                {options.map((id) => (
                  <option key={id} value={id}>
                    {providerName(id)}
                  </option>
                ))}
              </select>
              <input
                aria-label={`Model id for model ${index + 1}`}
                data-testid={`order-model-${index}`}
                list="order-model-suggestions"
                value={row.model}
                onChange={(event) => order.edit(row.key, { model: event.target.value })}
                placeholder="model id"
                className={`${fieldClass} min-w-[12rem] flex-1`}
              />
              <label className="flex items-center gap-1 text-xs text-ink-soft">
                <input
                  type="checkbox"
                  data-testid={`order-enabled-${index}`}
                  checked={row.enabled}
                  onChange={(event) => order.edit(row.key, { enabled: event.target.checked })}
                  className="h-3.5 w-3.5 accent-accent"
                />
                Enabled
              </label>
              <button
                type="button"
                data-testid={`order-test-${index}`}
                disabled={order.testingKey === row.key || !row.model.trim()}
                onClick={() => order.testRow(row)}
                className={smallButton}
              >
                Test
              </button>
              <button
                type="button"
                aria-label={`Move model ${index + 1} up`}
                data-testid={`order-up-${index}`}
                disabled={index === 0}
                onClick={() => order.move(index, -1)}
                className={smallButton}
              >
                ↑
              </button>
              <button
                type="button"
                aria-label={`Move model ${index + 1} down`}
                data-testid={`order-down-${index}`}
                disabled={index === order.rows.length - 1}
                onClick={() => order.move(index, 1)}
                className={smallButton}
              >
                ↓
              </button>
              <button
                type="button"
                aria-label={`Remove model ${index + 1}`}
                data-testid={`order-remove-${index}`}
                onClick={() => order.remove(row.key)}
                className="rounded-md border border-red-200 px-2 py-1 text-xs font-semibold text-red-600 hover:bg-red-50"
              >
                Remove
              </button>
              {!keyed && (
                <span
                  data-testid="order-row-nokey"
                  className="rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-700"
                >
                  no key
                </span>
              )}
              {result && (
                <span
                  role="status"
                  data-testid={`order-test-result-${index}`}
                  className={`text-xs ${result.ok ? "text-emerald-700" : "text-red-600"}`}
                >
                  {result.ok ? "Working" : `Failed (${safeErrorLabel(result.error)})`}
                </span>
              )}
            </li>
          );
        })}
      </ul>
      <datalist id="order-model-suggestions">
        {suggestions.map((model) => (
          <option key={model} value={model} />
        ))}
      </datalist>

      {admin && order.embedding && (
        <div className="space-y-1">
          <label className="block text-xs font-medium text-ink-soft">
            Embedding model
            <select
              data-testid="admin-embedding"
              value={`${order.embedding.provider}/${order.embedding.model}`}
              onChange={(event) => {
                const next = admin.embedding_options.find(
                  (o) => `${o.provider}/${o.model}` === event.target.value,
                );
                if (next) order.setEmbedding(next);
              }}
              className={`${fieldClass} mt-1 block`}
            >
              {admin.embedding_options.map((option) => (
                <option key={`${option.provider}/${option.model}`} value={`${option.provider}/${option.model}`}>
                  {providerName(option.provider)} · {option.model}
                </option>
              ))}
            </select>
          </label>
          <p className="text-[11px] text-ink-faint">
            Changing the embedding model rebuilds every stored vector in the background.
          </p>
          {reindex && reindex.status !== "idle" && (
            <p data-testid="admin-reindex-status" className="text-xs text-ink-soft">
              Reindex {reindex.status}
              {reindex.target ? ` (${reindex.target})` : ""} · {reindex.stored} documents
              {reindex.error ? ` · ${safeErrorLabel(reindex.error)}` : ""}
            </p>
          )}
          <button
            type="button"
            data-testid="admin-reindex-start"
            disabled={order.reindexing}
            onClick={order.startReindex}
            className={smallButton}
          >
            Reindex now
          </button>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <button
          type="button"
          data-testid="order-add"
          disabled={selectable.length === 0}
          onClick={() => order.add(newRow(selectable[0]))}
          className={smallButton}
        >
          Add model
        </button>
        <button
          type="button"
          data-testid="order-save"
          disabled={order.saving || hasBlankModel(order.rows)}
          onClick={order.save}
          className="rounded-md bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:bg-accent-strong disabled:opacity-40"
        >
          Save order
        </button>
        {order.notice && (
          <span
            role="status"
            data-testid="order-notice"
            className={`text-xs ${order.notice.kind === "ok" ? "text-emerald-700" : "text-red-600"}`}
          >
            {order.notice.text}
          </span>
        )}
      </div>
    </section>
  );
}
