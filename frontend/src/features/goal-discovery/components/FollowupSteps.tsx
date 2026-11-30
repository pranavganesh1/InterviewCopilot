import type { PreparationPreferences } from "../../../lib/api";
import type { ToggleListKey } from "../types";
import { useGoalDiscovery } from "../useGoalDiscovery";
import { FollowupQuestions } from "./FollowupQuestions";

type View = ReturnType<typeof useGoalDiscovery>;

export function FollowupSteps({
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
  const { step, selected, setSkipped, setDraft, setEditingFocus } = view;

  return (
    <div className="space-y-3">
      <FollowupQuestions
        view={view}
        preferences={preferences}
        pending={pending}
        onSaveDetails={onSaveDetails}
        onSelectRole={onSelectRole}
        onToggleList={onToggleList}
      />
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={pending}
          onClick={() =>
            setSkipped((prev) => {
              const next = new Set(prev);
              if (step) next.add(step);
              return next;
            })
          }
          className="text-xs font-medium text-ink-soft hover:text-ink"
        >
          Skip for now
        </button>
        <button
          type="button"
          disabled={pending}
          onClick={() => {
            setDraft(selected);
            setEditingFocus(true);
          }}
          className="text-xs font-medium text-ink-soft hover:text-ink"
        >
          Change focus
        </button>
      </div>
    </div>
  );
}
