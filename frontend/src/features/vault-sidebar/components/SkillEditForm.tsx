import { useState } from "react";

export function SkillEditForm({
  title,
  busy,
  onCancel,
  onSave,
}: {
  title: string;
  busy: boolean;
  onCancel: () => void;
  onSave: (title: string) => void;
}) {
  const [draft, setDraft] = useState(title);
  return (
    <form
      className="flex flex-wrap items-center gap-1.5 rounded-xl border border-accent/30 bg-surface p-2"
      onSubmit={(e) => {
        e.preventDefault();
        if (!draft.trim() || busy) return;
        onSave(draft.trim());
      }}
    >
      <input
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        maxLength={255}
        className="min-w-0 flex-1 rounded-lg border border-line px-2 py-1.5 text-xs outline-none focus:border-accent"
        aria-label="Skill name"
      />
      <button
        type="submit"
        disabled={busy || !draft.trim()}
        className="text-[11px] font-semibold text-accent-strong disabled:opacity-40"
      >
        Save
      </button>
      <button type="button" onClick={onCancel} className="text-[11px] text-ink-soft">
        Cancel
      </button>
    </form>
  );
}
