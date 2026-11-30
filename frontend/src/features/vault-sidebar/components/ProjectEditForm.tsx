import { useState } from "react";
import type { VaultItem } from "../../../lib/api";
import { PROJECT_DETAIL_KEYS, PROJECT_FIELD_LABELS } from "../constants";

export function ProjectEditForm({
  item,
  busy,
  onCancel,
  onSave,
}: {
  item: VaultItem;
  busy: boolean;
  onCancel: () => void;
  onSave: (title: string, details: Record<string, string>) => void;
}) {
  const [title, setTitle] = useState(item.title);
  const [details, setDetails] = useState<Record<string, string>>({});
  // Reset the form when a different vault item is opened. This is the
  // render-time "adjust state when props change" pattern, not an effect.
  const [sourceItem, setSourceItem] = useState(item);
  if (sourceItem !== item) {
    setSourceItem(item);
    const existing = item.details || {};
    const keys =
      item.category === "project"
        ? [...PROJECT_DETAIL_KEYS]
        : Object.keys(existing).length
          ? Object.keys(existing)
          : ["institution", "degree", "dates"];
    const next: Record<string, string> = {};
    for (const key of keys) {
      next[key] = String(existing[key] || "");
    }
    setTitle(item.title);
    setDetails(next);
  }

  return (
    <form
      className="space-y-2 rounded-2xl border border-accent/30 bg-surface p-3"
      onSubmit={(e) => {
        e.preventDefault();
        if (!title.trim() || busy) return;
        const cleaned: Record<string, string> = {};
        for (const [key, value] of Object.entries(details)) {
          cleaned[key] = value.trim();
        }
        onSave(title.trim(), cleaned);
      }}
    >
      <input
        value={title}
        onChange={(e) => setTitle(e.target.value)}
        maxLength={255}
        className="w-full rounded-lg border border-line px-2 py-1.5 text-sm outline-none focus:border-accent"
        aria-label="Item title"
      />
      {Object.keys(details).map((key) => (
        <label key={key} className="block text-[11px] text-ink-soft">
          <span className="font-medium">
            {PROJECT_FIELD_LABELS[key] || key}
          </span>
          <input
            value={details[key] ?? ""}
            onChange={(e) =>
              setDetails((prev) => ({ ...prev, [key]: e.target.value }))
            }
            className="mt-0.5 w-full rounded-lg border border-line px-2 py-1 text-xs text-ink outline-none focus:border-accent"
          />
        </label>
      ))}
      <div className="flex gap-2 pt-1">
        <button
          type="submit"
          disabled={busy || !title.trim()}
          className="rounded-lg bg-accent px-2.5 py-1 text-[11px] font-semibold text-white disabled:opacity-40"
        >
          Save
        </button>
        <button
          type="button"
          onClick={onCancel}
          className="rounded-lg px-2.5 py-1 text-[11px] text-ink-soft"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}
