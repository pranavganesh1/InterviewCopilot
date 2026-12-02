import {
  defaultModelFor,
  PROVIDERS,
  type OrderEntry,
  type ProviderId,
} from "../../lib/api/providers";

/** One editable row. ``key`` only identifies the row in React; it is never sent. */
export interface OrderRow extends OrderEntry {
  key: string;
}

let counter = 0;
const nextKey = () => `row-${++counter}`;

export function toRows(entries: readonly OrderEntry[]): OrderRow[] {
  return entries.map((entry) => ({ ...entry, key: nextKey() }));
}

export function toEntries(rows: readonly OrderRow[]): OrderEntry[] {
  return rows.map(({ provider, model, enabled }) => ({
    provider,
    model: model.trim(),
    enabled,
  }));
}

export function newRow(provider: ProviderId): OrderRow {
  return { key: nextKey(), provider, model: defaultModelFor(provider), enabled: true };
}

/** Swap a row with its neighbour; out-of-range moves leave the list unchanged. */
export function moveRow<T>(rows: readonly T[], index: number, delta: -1 | 1): T[] {
  const target = index + delta;
  if (target < 0 || target >= rows.length) return [...rows];
  const next = [...rows];
  [next[index], next[target]] = [next[target], next[index]];
  return next;
}

export function providerName(id: ProviderId): string {
  return PROVIDERS.find((p) => p.id === id)?.name ?? id;
}

/** Model-id suggestions for a datalist: the catalog default of every provider. */
export function modelSuggestions(): string[] {
  return PROVIDERS.map((p) => defaultModelFor(p.id)).filter(Boolean);
}

/** Rows the backend would reject or cannot save: blank model ids. */
export function hasBlankModel(rows: readonly OrderRow[]): boolean {
  return rows.some((row) => !row.model.trim());
}
