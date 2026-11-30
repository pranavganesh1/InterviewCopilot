import type { PreparationPreferences } from "../../lib/api";
import type { FollowupStep, GoalOption, ResumeHighlights } from "./types";

export const STEP_ORDER: Exclude<FollowupStep, "interests" | null>[] = [
  "technical_role",
  "technical_areas",
  "skills",
  "projects",
  "project_aspects",
  "placement_target",
  "placement_role",
  "behavioral",
];

export function isStepApplicable(
  step: Exclude<FollowupStep, "interests" | null>,
  prefs: PreparationPreferences | null | undefined,
): boolean {
  const interests = prefs?.interests ?? [];
  switch (step) {
    case "technical_role":
      return interests.includes("technical") && !prefs?.target_role;
    case "technical_areas":
      return interests.includes("technical") && !(prefs?.technical_areas?.length ?? 0);
    case "skills":
      return interests.includes("skill") && !(prefs?.focus_skills?.length ?? 0);
    case "projects":
      return interests.includes("project") && !(prefs?.focus_projects?.length ?? 0);
    case "project_aspects":
      return (
        interests.includes("project") &&
        (prefs?.focus_projects?.length ?? 0) > 0 &&
        !(prefs?.project_aspects?.length ?? 0)
      );
    case "placement_target":
      return interests.includes("placement") && !prefs?.placement_target;
    case "placement_role":
      return interests.includes("placement") && !prefs?.target_role;
    case "behavioral":
      return (
        interests.includes("behavioral") &&
        !(prefs?.experience_level || prefs?.behavioral_goals)
      );
    default:
      return false;
  }
}

export function deriveNextStep(
  prefs: PreparationPreferences | null | undefined,
  skipped: Set<string>,
): FollowupStep {
  if (!(prefs?.interests?.length ?? 0)) return "interests";
  for (const step of STEP_ORDER) {
    if (skipped.has(step)) continue;
    if (isStepApplicable(step, prefs)) return step;
  }
  return null;
}

export function buildChipItems({
  suggestedSkills,
  suggestedProjects,
  suggestedRoles,
  suggestedTechnicalAreas,
  projectOptions,
  projectAspectOptions,
  resumeHighlights,
}: {
  suggestedSkills: string[];
  suggestedProjects: string[];
  suggestedRoles: string[];
  suggestedTechnicalAreas: string[];
  projectOptions: GoalOption[];
  projectAspectOptions: GoalOption[];
  resumeHighlights?: ResumeHighlights;
}) {
  const skillItems = (
    suggestedSkills.length ? suggestedSkills : (resumeHighlights?.skills ?? [])
  ).map((s) => ({ id: s, label: s }));
  const areaItems = (
    suggestedTechnicalAreas.length
      ? suggestedTechnicalAreas
      : [...suggestedSkills, ...suggestedProjects]
  ).map((s) => ({ id: s, label: s }));
  const projectItems: GoalOption[] =
    projectOptions.length > 0
      ? projectOptions.map((p) => ({
        id: p.id || p.label,
        label: p.label,
        subtitle: p.subtitle,
      }))
      : suggestedProjects.map((p) => ({ id: p, label: p }));
  const roleItems = [
    ...suggestedRoles.map((r) => ({ id: r, label: r })),
    ...(!suggestedRoles.includes("I'm still exploring")
      ? [{ id: "I'm still exploring", label: "I'm not sure yet" }]
      : []),
  ];
  const aspectItems: GoalOption[] =
    projectAspectOptions.length > 0
      ? projectAspectOptions
      : [
        { id: "architecture", label: "Project architecture" },
        { id: "implementation", label: "Technical implementation" },
        { id: "challenges", label: "Challenges and solutions" },
        { id: "technologies", label: "Technologies used" },
        { id: "research", label: "Research contributions" },
        { id: "deep_dive", label: "Complete project deep dive" },
      ];

  const highlightSkills =
    resumeHighlights?.skills?.slice(0, 4) ?? suggestedSkills.slice(0, 4);
  const highlightProjects =
    resumeHighlights?.projects?.slice(0, 3) ?? suggestedProjects.slice(0, 3);

  return {
    skillItems,
    areaItems,
    projectItems,
    roleItems,
    aspectItems,
    highlightSkills,
    highlightProjects,
  };
}

export function buildSummaryBits({
  selected,
  options,
  preferences,
  technicalAreas,
  focusSkills,
  focusProjects,
  projectAspects,
  aspectItems,
}: {
  selected: string[];
  options: GoalOption[];
  preferences: PreparationPreferences | null | undefined;
  technicalAreas: string[];
  focusSkills: string[];
  focusProjects: string[];
  projectAspects: string[];
  aspectItems: GoalOption[];
}): string[] {
  const summaryBits: string[] = [];
  if (selected.length) {
    summaryBits.push(
      selected.map((id) => options.find((o) => o.id === id)?.label ?? id).join(", "),
    );
  }
  if (preferences?.target_role) summaryBits.push(`Role: ${preferences.target_role}`);
  if (technicalAreas.length) summaryBits.push(`Areas: ${technicalAreas.join(", ")}`);
  if (focusSkills.length) summaryBits.push(`Skills: ${focusSkills.join(", ")}`);
  if (focusProjects.length) summaryBits.push(`Projects: ${focusProjects.join(", ")}`);
  if (projectAspects.length) {
    const labels = projectAspects.map(
      (a) => aspectItems.find((o) => o.id === a)?.label ?? a,
    );
    summaryBits.push(`Project focus: ${labels.join(", ")}`);
  }
  if (preferences?.placement_target) {
    summaryBits.push(`Placement: ${preferences.placement_target}`);
  }
  if (preferences?.behavioral_goals) {
    summaryBits.push(`HR focus: ${preferences.behavioral_goals}`);
  }
  return summaryBits;
}
