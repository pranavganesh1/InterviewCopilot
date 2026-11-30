import type { VaultItem } from "../../../lib/api";
import { experienceFields } from "../helpers";
import { EmptyState } from "./EmptyState";
import { ProjectEditForm } from "./ProjectEditForm";

export function ExperiencePanel({
  experience,
  editingId,
  busy,
  onEdit,
  onCancelEdit,
  onSave,
  onRemove,
}: {
  experience: VaultItem[];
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
      id="profile-panel-experience"
      aria-labelledby="profile-tab-experience"
      data-testid="profile-tabpanel-experience"
      className="space-y-2 profile-item-fade"
    >
      {experience.length === 0 ? (
        <EmptyState
          title="No internships yet"
          body="Internships and roles from your resume or chat appear here."
        />
      ) : (
        experience.map((item) => {
          const { org, role, dates, summary } = experienceFields(item);
          return (
            <article
              key={item.id}
              className="rounded-2xl border border-line/80 bg-surface p-3 transition hover:-translate-y-0.5 hover:shadow-card"
            >
              <p className="text-sm font-semibold text-ink">{role}</p>
              {org && <p className="text-xs text-ink-soft">{org}</p>}
              {dates && (
                <p className="mt-1 text-[11px] text-ink-faint">{dates}</p>
              )}
              {summary && (
                <p className="mt-1.5 line-clamp-3 text-xs text-ink-soft">{summary}</p>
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
            </article>
          );
        })
      )}
    </div>
  );
}
