import { useEffect, useMemo, useState } from "react";
import { buildChipItems, buildSummaryBits, deriveNextStep } from "./helpers";
import type { GoalDiscoveryProps } from "./types";

/** Local UI state and derived view data for the goal-discovery card. */
export function useGoalDiscovery({
  options,
  preferences,
  suggestedSkills,
  suggestedProjects,
  suggestedRoles = [],
  suggestedTechnicalAreas = [],
  projectOptions = [],
  projectAspectOptions = [],
  resumeHighlights,
  followupsComplete,
  goalsReady,
  phase,
  showGoalMenu,
}: GoalDiscoveryProps) {
  const selected = preferences?.interests ?? [];
  const [draft, setDraft] = useState<string[]>(selected);
  const [customRole, setCustomRole] = useState(preferences?.target_role ?? "");
  const [skipped, setSkipped] = useState<Set<string>>(new Set());
  const [editingFocus, setEditingFocus] = useState(false);

  useEffect(() => {
    setCustomRole(preferences?.target_role ?? "");
  }, [preferences?.target_role]);

  const selectedKey = selected.join("|");
  useEffect(() => {
    setDraft(selected);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedKey]);

  const step = useMemo(
    () => deriveNextStep(preferences, skipped),
    [preferences, skipped],
  );

  const detailsDone =
    !editingFocus &&
    selected.length > 0 &&
    (followupsComplete === true || goalsReady || step === null);

  const focusSkills = preferences?.focus_skills ?? [];
  const focusProjects = preferences?.focus_projects ?? [];
  const technicalAreas = preferences?.technical_areas ?? [];
  const projectAspects = preferences?.project_aspects ?? [];

  const chips = buildChipItems({
    suggestedSkills,
    suggestedProjects,
    suggestedRoles,
    suggestedTechnicalAreas,
    projectOptions,
    projectAspectOptions,
    resumeHighlights,
  });
  const summaryBits = buildSummaryBits({
    selected,
    options,
    preferences,
    technicalAreas,
    focusSkills,
    focusProjects,
    projectAspects,
    aspectItems: chips.aspectItems,
  });

  const showInterestPicker =
    editingFocus ||
    showGoalMenu ||
    (phase === "goals" && !selected.length) ||
    step === "interests";

  return {
    selected,
    draft,
    setDraft,
    customRole,
    setCustomRole,
    skipped,
    setSkipped,
    editingFocus,
    setEditingFocus,
    step,
    detailsDone,
    focusSkills,
    focusProjects,
    technicalAreas,
    projectAspects,
    ...chips,
    summaryBits,
    showInterestPicker,
  };
}
