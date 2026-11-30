import type { VaultItem } from "../../../lib/api";
import { educationFields } from "../helpers";
import { EmptyState } from "./EmptyState";
import { ProjectEditForm } from "./ProjectEditForm";

export function EducationPanel({
  education,
  editingId,
  busy,
  onEdit,
  onCancelEdit,
  onSave,
  onRemove,
}: {
  education: VaultItem[];
  editingId: string | null;
  busy: boolean;
  onEdit: (id: string) => void;
  onCancelEdit: () => void;
  onSave: (id: string, title: string, details: Record<string, string>) => void;
  onRemove: (id: string) => void;
}) {
  return (
    <div
      role="tabpanel"
      id="profile-panel-education"
      aria-labelledby="profile-tab-education"
      data-testid="profile-tabpanel-education"
      className="space-y-2 profile-item-fade"
    >
      {education.length === 0 ? (
        <EmptyState
          title="No education yet"
          body="Optional — add a degree or program whenever you’re ready."
        />
      ) : (
        <ol className="relative space-y-3 border-l border-accent/25 pl-4">
          {education.map((item) => {
            const { institution, degree, dates } = educationFields(item);
            return (
              <li key={item.id} className="relative">
                <span className="absolute -left-[1.3rem] top-1.5 h-2.5 w-2.5 rounded-full bg-accent ring-2 ring-surface" />
                <div className="rounded-2xl border border-line/80 bg-surface p-3 transition hover:-translate-y-0.5 hover:shadow-card">
                  <p className="text-sm font-semibold text-ink">{degree}</p>
                  {institution && (
                    <p className="text-xs text-ink-soft">{institution}</p>
                  )}
                  {dates && (
                    <p className="mt-1 text-[11px] text-ink-faint">{dates}</p>
                  )}
                  <div className="mt-2 flex gap-2">
                    <button
                      type="button"
                      className="text-[11px] font-medium text-accent-strong hover:underline"
                      onClick={() => onEdit(item.id)}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      aria-label={`Remove ${item.title}`}
                      disabled={busy}
                      className="text-[11px] text-ink-faint hover:text-red-600 disabled:opacity-40"
                      onClick={() => onRemove(item.id)}
                    >
                      Remove
                    </button>
                  </div>
                </div>
                {editingId === item.id && (
                  <div className="mt-2">
                    <ProjectEditForm
                      item={item}
                      busy={busy}
                      onCancel={onCancelEdit}
                      onSave={(title, details) => onSave(item.id, title, details)}
                    />
                  </div>
                )}
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
