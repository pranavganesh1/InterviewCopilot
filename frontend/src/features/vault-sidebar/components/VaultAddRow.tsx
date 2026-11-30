import { MANUAL_CATEGORIES, type ManualCategory } from "../constants";

export function VaultAddRow({
  adding,
  category,
  title,
  pending,
  busy,
  loading,
  error,
  onOpen,
  onCategoryChange,
  onTitleChange,
  onSubmit,
  onCancel,
}: {
  adding: boolean;
  category: ManualCategory;
  title: string;
  pending: boolean;
  busy: boolean;
  loading: boolean;
  error: string | null;
  onOpen: () => void;
  onCategoryChange: (category: ManualCategory) => void;
  onTitleChange: (value: string) => void;
  onSubmit: (category: ManualCategory, title: string) => void;
  onCancel: () => void;
}) {
  return (
    <div className="shrink-0 border-b border-line/70 px-4 py-2">
      {!adding ? (
        <button
          type="button"
          data-testid="vault-add-open"
          disabled={busy || loading}
          onClick={onOpen}
          className="text-xs font-semibold text-accent-strong hover:underline disabled:opacity-40"
        >
          + Add item manually
        </button>
      ) : (
        <form
          data-testid="vault-add-form"
          className="space-y-2"
          onSubmit={(e) => {
            e.preventDefault();
            const trimmed = title.trim();
            if (!trimmed || pending) return;
            onSubmit(category, trimmed);
          }}
        >
          <div className="flex flex-wrap gap-2">
            <label className="sr-only" htmlFor="vault-add-category">
              Category
            </label>
            <select
              id="vault-add-category"
              data-testid="vault-add-category"
              value={category}
              disabled={pending}
              onChange={(e) =>
                onCategoryChange(e.target.value as ManualCategory)
              }
              className="rounded-lg border border-line bg-surface px-2 py-1.5 text-xs text-ink outline-none focus:border-accent"
            >
              {MANUAL_CATEGORIES.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <input
              data-testid="vault-add-title"
              value={title}
              onChange={(e) => onTitleChange(e.target.value)}
              maxLength={255}
              required
              disabled={pending}
              placeholder="Title"
              aria-label="Item title"
              className="min-w-0 flex-1 rounded-lg border border-line px-2 py-1.5 text-xs outline-none focus:border-accent"
            />
          </div>
          {error && (
            <p
              role="alert"
              data-testid="vault-add-error"
              className="text-xs text-red-700"
            >
              {error}
            </p>
          )}
          <div className="flex gap-2">
            <button
              type="submit"
              data-testid="vault-add-submit"
              disabled={pending || !title.trim()}
              className="rounded-lg bg-accent px-2.5 py-1 text-[11px] font-semibold text-white disabled:opacity-40"
            >
              {pending ? "Adding…" : "Add"}
            </button>
            <button
              type="button"
              data-testid="vault-add-cancel"
              disabled={pending}
              onClick={onCancel}
              className="rounded-lg px-2.5 py-1 text-[11px] text-ink-soft"
            >
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
