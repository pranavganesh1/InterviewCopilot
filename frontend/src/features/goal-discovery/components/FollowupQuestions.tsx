import type { PreparationPreferences } from "../../../lib/api";
import type { ToggleListKey } from "../types";
import { useGoalDiscovery } from "../useGoalDiscovery";
import { ChipRow } from "./ChipRow";

type View = ReturnType<typeof useGoalDiscovery>;

/** Step-specific questions; navigation controls live in FollowupSteps. */
export function FollowupQuestions({
  view,
  preferences,
  pending,
  onSaveDetails,
  onSelectRole,
  onToggleList,
}: {
  view: View;
  preferences: PreparationPreferences | null | undefined;
  pending?: boolean;
  onSaveDetails: (patch: Partial<PreparationPreferences>) => void;
  onSelectRole: (role: string) => void;
  onToggleList: (key: ToggleListKey, value: string) => void;
}) {
  const {
    step,
    customRole,
    setCustomRole,
    roleItems,
    areaItems,
    technicalAreas,
    skillItems,
    focusSkills,
    projectItems,
    focusProjects,
    aspectItems,
    projectAspects,
    highlightSkills,
  } = view;

  return (
    <>
      {step === "technical_role" && (
        <div className="space-y-2">
          <p className="text-sm font-medium text-ink">
            Based on your background, which role are you targeting?
          </p>
          <ChipRow
            items={roleItems}
            activeValues={preferences?.target_role ? [preferences.target_role] : []}
            pending={pending}
            onToggle={onSelectRole}
          />
          <label className="block text-xs text-ink-soft">
            Or type a custom role
            <input
              data-testid="goal-target-role"
              value={customRole}
              disabled={pending}
              onChange={(e) => setCustomRole(e.target.value)}
              onBlur={() => {
                const v = customRole.trim();
                if (v !== (preferences?.target_role ?? "")) {
                  onSaveDetails({ target_role: v || null });
                }
              }}
              placeholder="e.g. Backend Intern"
              className="mt-1 w-full rounded-md border border-stone-200 bg-surface px-3 py-2 text-sm text-ink"
            />
          </label>
        </div>
      )}

      {step === "technical_areas" && (
        <div>
          <p className="text-sm font-medium text-ink">
            {highlightSkills.length
              ? `I noticed ${highlightSkills.slice(0, 3).join(", ")} in your profile. Which areas would you like to practice?`
              : "Which technical areas would you like to practice?"}
          </p>
          <ChipRow
            items={areaItems}
            activeValues={technicalAreas}
            pending={pending}
            onToggle={(id) => onToggleList("technical_areas", id)}
            activeClass="palette-fixed bg-indigo-600 text-white"
          />
        </div>
      )}

      {step === "skills" && (
        <div>
          <p className="text-sm font-medium text-ink">
            {skillItems.length
              ? `Your resume mentions ${skillItems
                .slice(0, 3)
                .map((s) => s.label)
                .join(", ")}. Which skill would you like to test first?`
              : "Which skill would you like to practice?"}
          </p>
          <ChipRow
            items={skillItems}
            activeValues={focusSkills}
            pending={pending}
            onToggle={(id) => onToggleList("focus_skills", id)}
            activeClass="palette-fixed bg-emerald-600 text-white"
          />
        </div>
      )}

      {step === "projects" && (
        <div>
          <p className="text-sm font-medium text-ink">
            I found these projects in your resume. Which one would you like to
            prepare for interviews?
          </p>
          <ChipRow
            items={projectItems}
            activeValues={focusProjects}
            pending={pending}
            onToggle={(id) => onToggleList("focus_projects", id)}
            activeClass="palette-fixed bg-sky-700 text-white"
          />
        </div>
      )}

      {step === "project_aspects" && (
        <div>
          <p className="text-sm font-medium text-ink">
            {focusProjects[0]
              ? (() => {
                const card = projectItems.find((p) => p.id === focusProjects[0]);
                const tech = card?.subtitle;
                return tech
                  ? `I noticed your “${focusProjects[0]}” project uses ${tech}. What would you like to practice?`
                  : `What should we practice for “${focusProjects[0]}”?`;
              })()
              : "What should we practice for your selected projects?"}
          </p>
          <ChipRow
            items={aspectItems}
            activeValues={projectAspects}
            pending={pending}
            onToggle={(id) => onToggleList("project_aspects", id)}
            activeClass="palette-fixed bg-sky-800 text-white"
          />
        </div>
      )}

      {step === "placement_target" && (
        <div>
          <p className="text-sm font-medium text-ink">
            Are you preparing for internship, full-time, or both?
          </p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {(["internship", "full-time", "both"] as const).map((opt) => (
              <button
                key={opt}
                type="button"
                disabled={pending}
                onClick={() => onSaveDetails({ placement_target: opt })}
                className={`rounded-md px-2.5 py-1 text-xs capitalize ${preferences?.placement_target === opt
                  ? "bg-accent text-white"
                  : "bg-surface text-ink ring-1 ring-stone-200"
                  }`}
              >
                {opt}
              </button>
            ))}
          </div>
        </div>
      )}

      {step === "placement_role" && (
        <div className="space-y-2">
          <p className="text-sm font-medium text-ink">
            Based on your background, which roles are you targeting?
          </p>
          <ChipRow
            items={roleItems}
            activeValues={preferences?.target_role ? [preferences.target_role] : []}
            pending={pending}
            onToggle={onSelectRole}
          />
          <label className="block text-xs text-ink-soft">
            Custom role
            <input
              value={customRole}
              disabled={pending}
              onChange={(e) => setCustomRole(e.target.value)}
              onBlur={() => {
                const v = customRole.trim();
                if (v !== (preferences?.target_role ?? "")) {
                  onSaveDetails({ target_role: v || null });
                }
              }}
              placeholder="Type a role"
              className="mt-1 w-full rounded-md border border-stone-200 bg-surface px-3 py-2 text-sm text-ink"
            />
          </label>
        </div>
      )}

      {step === "behavioral" && (
        <label className="block text-sm font-medium text-ink">
          Experience / HR goal
          <input
            defaultValue={preferences?.behavioral_goals ?? ""}
            disabled={pending}
            onBlur={(e) => {
              const v = e.target.value.trim();
              if (v !== (preferences?.behavioral_goals ?? "")) {
                onSaveDetails({
                  behavioral_goals: v || null,
                  experience_level: preferences?.experience_level ?? "student",
                });
              }
            }}
            placeholder="e.g. first internship interviews"
            className="mt-1 w-full rounded-md border border-stone-200 bg-surface px-3 py-2 text-sm font-normal text-ink"
          />
        </label>
      )}

    </>
  );
}
