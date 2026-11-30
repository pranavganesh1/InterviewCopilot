import type { VaultItem } from "../../../lib/api";
import { achievementDetail } from "../helpers";
import { EmptyState } from "./EmptyState";
import { SkillEditForm } from "./SkillEditForm";

export function AchievementsPanel({
  achievements,
  editingId,
  busy,
  onEdit,
  onCancelEdit,
  onSaveTitle,
  onRemove,
}: {
  achievements: VaultItem[];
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
      id="profile-panel-achievements"
      aria-labelledby="profile-tab-achievements"
      data-testid="profile-tabpanel-achievements"
      className="space-y-2 profile-item-fade"
    >
      {achievements.length === 0 ? (
        <EmptyState
          title="No achievements yet"
          body="Awards, publications, and highlights show up here when extracted."
        />
      ) : (
        <ul className="space-y-2">
          {achievements.map((item) => {
            const detail = achievementDetail(item);
            return (
              <li
                key={item.id}
                className="rounded-2xl border border-line/80 bg-surface p-3 transition hover:-translate-y-0.5 hover:shadow-card"
              >
                <p className="text-sm font-semibold text-ink">{item.title}</p>
                {detail && (
                  <p className="mt-1 text-xs text-ink-soft">{detail}</p>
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
                    <SkillEditForm
                      title={item.title}
                      busy={busy}
                      onCancel={onCancelEdit}
                      onSave={(title) => onSaveTitle(item.id, title)}
                    />
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
