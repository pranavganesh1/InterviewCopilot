import type { VaultItem } from "../../../lib/api";
import { EmptyState } from "./EmptyState";
import { SkillEditForm } from "./SkillEditForm";

export function SkillsPanel({
  skills,
  editingId,
  busy,
  onEdit,
  onCancelEdit,
  onSaveTitle,
  onRemove,
}: {
  skills: VaultItem[];
  editingId: string | null;
  busy: boolean;
  onEdit: (id: string) => void;
  onCancelEdit: () => void;
  onSaveTitle: (id: string, title: string) => void;
  onRemove: (id: string) => void;
}) {
  return (
    <div
      role="tabpanel"
      id="profile-panel-skills"
      aria-labelledby="profile-tab-skills"
      data-testid="profile-tabpanel-skills"
      className="profile-item-fade"
    >
      {skills.length === 0 ? (
        <EmptyState
          title="No skills yet"
          body="Chat with Chanakya or upload a resume to add skills."
        />
      ) : (
        <ul className="flex flex-wrap gap-2">
          {skills.map((item) =>
            editingId === item.id ? (
              <li key={item.id} className="w-full">
                <SkillEditForm
                  title={item.title}
                  busy={busy}
                  onCancel={onCancelEdit}
                  onSave={(title) => onSaveTitle(item.id, title)}
                />
              </li>
            ) : (
              <li key={item.id} className="group relative">
                <button
                  type="button"
                  onClick={() => onEdit(item.id)}
                  className="rounded-full border border-accent/15 bg-accent-soft/80 px-3 py-1.5 text-xs font-medium text-accent-strong transition hover:-translate-y-0.5 hover:shadow-card focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
                  title="Edit skill"
                >
                  {item.title}
                </button>
                <button
                  type="button"
                  aria-label={`Remove ${item.title}`}
                  disabled={busy}
                  onClick={() => onRemove(item.id)}
                  className="absolute -right-1 -top-1 grid h-5 w-5 place-items-center rounded-full bg-surface text-[10px] text-ink-soft opacity-0 shadow-card ring-1 ring-line transition group-hover:opacity-100 group-focus-within:opacity-100 focus-visible:opacity-100 focus-visible:outline-2 focus-visible:outline-accent disabled:opacity-40"
                >
                  ×
                </button>
              </li>
            ),
          )}
        </ul>
      )}
    </div>
  );
}
