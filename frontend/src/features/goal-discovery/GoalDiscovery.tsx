import { FollowupSteps } from "./components/FollowupSteps";
import { GoalPlan } from "./components/GoalPlan";
import { InterestPicker } from "./components/InterestPicker";
import type { GoalDiscoveryProps, ToggleListKey } from "./types";
import { useGoalDiscovery } from "./useGoalDiscovery";

export type { GoalOption } from "./types";
export type { FollowupStep } from "./types";

export default function GoalDiscovery(props: GoalDiscoveryProps) {
  const {
    options,
    preferences,
    pending,
    confirmPending,
    confirmError,
    phase,
    showGoalMenu,
    onSaveInterests,
    onSaveDetails,
    onConfirmGoals,
    onConfirmAndStart,
  } = props;
  const view = useGoalDiscovery(props);

  if (phase === "profile" && !showGoalMenu) return null;

  function toggleInterest(id: string) {
    view.setDraft((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  }

  function toggleList(key: ToggleListKey, value: string) {
    const cur = preferences?.[key] ?? [];
    const next = cur.includes(value)
      ? cur.filter((x) => x !== value)
      : [...cur, value];
    onSaveDetails({ [key]: next });
  }

  function selectRole(role: string) {
    view.setCustomRole(role);
    if (role !== (preferences?.target_role ?? "")) {
      onSaveDetails({ target_role: role });
    }
  }

  return (
    <div
      className="space-y-3 rounded-lg border border-accent/25 bg-accent-soft/40 p-4"
      data-testid="goal-discovery"
    >
      {view.showInterestPicker && (
        <InterestPicker
          options={options}
          draft={view.draft}
          pending={pending}
          highlightSkills={view.highlightSkills}
          highlightProjects={view.highlightProjects}
          onToggleInterest={toggleInterest}
          onContinue={() => {
            view.setSkipped(new Set());
            view.setEditingFocus(false);
            onSaveInterests(view.draft);
          }}
        />
      )}

      {!view.showInterestPicker && !view.detailsDone && view.step && (
        <FollowupSteps
          view={view}
          preferences={preferences}
          pending={pending}
          onSaveDetails={onSaveDetails}
          onSelectRole={selectRole}
          onToggleList={toggleList}
        />
      )}

      {view.detailsDone && (
        <GoalPlan
          summaryBits={view.summaryBits}
          confirmError={confirmError}
          preferences={preferences}
          pending={pending}
          confirmPending={confirmPending}
          onConfirmGoals={onConfirmGoals}
          onConfirmAndStart={onConfirmAndStart}
          onAdjust={() => {
            view.setDraft(view.selected);
            view.setEditingFocus(true);
            view.setSkipped(new Set());
          }}
        />
      )}
    </div>
  );
}
