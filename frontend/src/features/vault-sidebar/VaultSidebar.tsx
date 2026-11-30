import type { ReactNode } from "react";
import type { VaultItem } from "../../lib/api";
import { AchievementsPanel } from "./components/AchievementsPanel";
import { EducationPanel } from "./components/EducationPanel";
import { ExperiencePanel } from "./components/ExperiencePanel";
import { ProjectsPanel } from "./components/ProjectsPanel";
import { SkillsPanel } from "./components/SkillsPanel";
import { VaultAddRow } from "./components/VaultAddRow";
import { VaultHeader } from "./components/VaultHeader";
import { VaultTabs } from "./components/VaultTabs";
import { useVaultSidebar } from "./useVaultSidebar";

export function VaultSidebar({
  items,
  loading = false,
  errorMessage,
  onRetry,
  percentComplete,
  nextHint,
  finished,
  canStartPreparing,
  finishPending,
  finishError,
  onGoToTracks,
  onFinish,
  resumePanel,
}: {
  items: VaultItem[];
  loading?: boolean;
  errorMessage?: string | null;
  onRetry?: () => void;
  percentComplete: number;
  nextHint: string;
  finished: boolean;
  canStartPreparing: boolean;
  finishPending?: boolean;
  finishError?: string | null;
  onGoToTracks: () => void;
  onFinish: () => void;
  resumePanel: ReactNode;
}) {
  const s = useVaultSidebar(items);
  const cancelEdit = () => s.setEditingId(null);
  const edit = (id: string) => s.setEditingId(id);
  const remove = (id: string) => s.remove.mutate(id);
  const saveTitle = (id: string, title: string) =>
    s.save.mutate({ id, title });
  const saveDetails = (
    id: string,
    title: string,
    details: Record<string, string>,
  ) => s.save.mutate({ id, title, details });
  const toggleExpand = (id: string) =>
    s.setExpandedId((current) => (current === id ? null : id));

  return (
    <div
      className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-3xl border border-line/70 bg-surface shadow-card"
      data-testid="profile-panel"
    >
      <VaultHeader
        percentComplete={percentComplete}
        nextHint={nextHint}
        finished={finished}
        canStartPreparing={canStartPreparing}
        finishPending={finishPending}
        finishError={finishError}
        onGoToTracks={onGoToTracks}
        onFinish={onFinish}
      />

      <VaultAddRow
        adding={s.adding}
        category={s.addCategory}
        title={s.addTitle}
        pending={s.create.isPending}
        busy={s.busy}
        loading={loading}
        error={s.createError}
        onOpen={() => {
          s.setAdding(true);
          s.create.reset();
        }}
        onCategoryChange={s.setAddCategory}
        onTitleChange={s.setAddTitle}
        onSubmit={(category, title) => s.create.mutate({ category, title })}
        onCancel={() => {
          s.setAdding(false);
          s.setAddTitle("");
          s.create.reset();
        }}
      />

      <VaultTabs tabs={s.tabs} tab={s.tab} onTabChange={s.setTab} />

      <div
        className="min-h-0 flex-1 overflow-x-hidden overflow-y-auto overscroll-contain px-4 py-3"
        data-testid="profile-panel-scroll"
      >
        {loading && (
          <div className="space-y-2" data-testid="profile-skeleton" aria-busy="true">
            {[1, 2, 3].map((n) => (
              <div key={n} className="h-12 animate-pulse rounded-xl bg-accent-soft/60" />
            ))}
          </div>
        )}

        {!loading && errorMessage && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3 text-xs text-red-700" role="alert">
            <p>{errorMessage}</p>
            {onRetry && (
              <button
                type="button"
                onClick={onRetry}
                className="mt-2 font-semibold text-accent-strong underline-offset-2 hover:underline"
              >
                Retry
              </button>
            )}
          </div>
        )}

        {!loading && !errorMessage && s.tab === "skills" && (
          <SkillsPanel
            skills={s.skills}
            editingId={s.editingId}
            busy={s.busy}
            onEdit={edit}
            onCancelEdit={cancelEdit}
            onSaveTitle={saveTitle}
            onRemove={remove}
          />
        )}

        {!loading && !errorMessage && s.tab === "projects" && (
          <ProjectsPanel
            projects={s.projects}
            editingId={s.editingId}
            expandedId={s.expandedId}
            busy={s.busy}
            onEdit={edit}
            onCancelEdit={cancelEdit}
            onToggleExpand={toggleExpand}
            onSave={saveDetails}
            onRemove={remove}
          />
        )}

        {!loading && !errorMessage && s.tab === "education" && (
          <EducationPanel
            education={s.education}
            editingId={s.editingId}
            busy={s.busy}
            onEdit={edit}
            onCancelEdit={cancelEdit}
            onSave={saveDetails}
            onRemove={remove}
          />
        )}

        {!loading && !errorMessage && s.tab === "experience" && (
          <ExperiencePanel
            experience={s.experience}
            editingId={s.editingId}
            busy={s.busy}
            onEdit={edit}
            onCancelEdit={cancelEdit}
            onSave={saveDetails}
            onRemove={remove}
          />
        )}

        {!loading && !errorMessage && s.tab === "achievements" && (
          <AchievementsPanel
            achievements={s.achievements}
            editingId={s.editingId}
            busy={s.busy}
            onEdit={edit}
            onCancelEdit={cancelEdit}
            onSaveTitle={saveTitle}
            onRemove={remove}
          />
        )}

        {!loading && !errorMessage && s.tab === "resume" && (
          <div
            role="tabpanel"
            id="profile-panel-resume"
            aria-labelledby="profile-tab-resume"
            data-testid="profile-tabpanel-resume"
            className="profile-item-fade"
          >
            {resumePanel}
          </div>
        )}

        {s.save.error instanceof Error && (
          <p className="mt-2 text-xs text-rose-600">{s.save.error.message}</p>
        )}
      </div>
    </div>
  );
}

export default VaultSidebar;
