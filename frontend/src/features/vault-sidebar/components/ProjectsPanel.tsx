import type { VaultItem } from "../../../lib/api";
import { labelledProjectRows, summaryLine, techList } from "../helpers";
import { EmptyState } from "./EmptyState";
import { ProjectEditForm } from "./ProjectEditForm";

export function ProjectsPanel({
  projects,
  editingId,
  expandedId,
  busy,
  onEdit,
  onCancelEdit,
  onToggleExpand,
  onSave,
  onRemove,
}: {
  projects: VaultItem[];
  editingId: string | null;
  expandedId: string | null;
  busy: boolean;
  onEdit: (id: string) => void;
  onCancelEdit: () => void;
  onToggleExpand: (id: string) => void;
  onSave: (id: string, title: string, details: Record<string, string>) => void;
  onRemove: (id: string) => void;
}) {
  return (
    <div
      role="tabpanel"
      id="profile-panel-projects"
      aria-labelledby="profile-tab-projects"
      data-testid="profile-tabpanel-projects"
      className="space-y-2 profile-item-fade"
    >
      {projects.length === 0 ? (
        <EmptyState
          title="No projects yet"
          body="Share a project in chat — Chanakya will save it here."
        />
      ) : (
        projects.map((item) => {
          const techs = techList(item);
          const open = expandedId === item.id;
          const rows = labelledProjectRows(item);
          if (editingId === item.id) {
            return (
              <ProjectEditForm
                key={item.id}
                item={item}
                busy={busy}
                onCancel={onCancelEdit}
                onSave={(title, details) => onSave(item.id, title, details)}
              />
            );
          }
          return (
            <article
              key={item.id}
              data-testid={`vault-project-card-${item.id}`}
              className="rounded-2xl border border-line/80 bg-surface p-3 transition hover:-translate-y-0.5 hover:shadow-card"
            >
              <div className="flex items-start gap-2">
                <button
                  type="button"
                  className="min-w-0 flex-1 text-left"
                  aria-expanded={open}
                  onClick={() => onToggleExpand(item.id)}
                >
                  <p className="text-sm font-semibold text-ink">{item.title}</p>
                  {summaryLine(item) && (
                    <p className="mt-0.5 line-clamp-2 text-xs text-ink-soft">
                      {summaryLine(item)}
                    </p>
                  )}
                  {techs.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1">
                      {techs.slice(0, 4).map((t) => (
                        <span
                          key={t}
                          className="rounded-md bg-accent-soft px-1.5 py-0.5 text-[10px] font-medium text-accent-strong"
                        >
                          {t}
                        </span>
                      ))}
                      {techs.length > 4 && (
                        <span className="text-[10px] text-ink-faint">
                          +{techs.length - 4}
                        </span>
                      )}
                    </div>
                  )}
                </button>
                <div className="flex shrink-0 items-center gap-1">
                  <button
                    type="button"
                    aria-label={`Edit ${item.title}`}
                    title="Edit"
                    onClick={() => onEdit(item.id)}
                    className="grid h-9 w-9 place-items-center rounded-lg text-ink-soft hover:bg-accent-soft hover:text-accent-strong focus-visible:outline-2 focus-visible:outline-accent"
                  >
                    <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" aria-hidden>
                      <path
                        d="M2.5 11.5 11 3l2 2-8.5 8.5H2.5v-2Z"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.4"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </button>
                  <button
                    type="button"
                    aria-label={`Remove ${item.title}`}
                    title="Remove"
                    disabled={busy}
                    onClick={() => onRemove(item.id)}
                    className="grid h-9 w-9 place-items-center rounded-lg text-ink-soft hover:bg-red-50 hover:text-red-600 focus-visible:outline-2 focus-visible:outline-accent disabled:opacity-40"
                  >
                    <svg viewBox="0 0 16 16" className="h-3.5 w-3.5" aria-hidden>
                      <path
                        d="M3 4.5h10M6 4.5V3h4v1.5M5.5 4.5l.5 8h4l.5-8"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.4"
                        strokeLinecap="round"
                      />
                    </svg>
                  </button>
                  <button
                    type="button"
                    aria-label={open ? "Collapse project" : "Expand project"}
                    aria-expanded={open}
                    onClick={() => onToggleExpand(item.id)}
                    className="grid h-9 w-9 place-items-center rounded-lg text-ink-soft hover:bg-accent-soft focus-visible:outline-2 focus-visible:outline-accent"
                  >
                    <svg
                      viewBox="0 0 16 16"
                      className={`h-3.5 w-3.5 transition ${open ? "rotate-180" : ""}`}
                      aria-hidden
                    >
                      <path
                        d="M4 6.5 8 10.5 12 6.5"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="1.6"
                        strokeLinecap="round"
                      />
                    </svg>
                  </button>
                </div>
              </div>
              {open && rows.length > 0 && (
                <dl className="mt-3 space-y-2 border-t border-line/70 pt-3">
                  {rows.map((row) => (
                    <div key={row.label}>
                      <dt className="text-[10px] font-medium uppercase tracking-wide text-ink-faint">
                        {row.label}
                      </dt>
                      <dd className="mt-0.5 text-xs text-ink">{row.value}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </article>
          );
        })
      )}
    </div>
  );
}
