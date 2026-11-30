import type { PreparationPreferences } from "../../lib/api";

export type GoalOption = { id: string; label: string; subtitle?: string };

export type FollowupStep =
  | "interests"
  | "technical_role"
  | "technical_areas"
  | "skills"
  | "projects"
  | "project_aspects"
  | "placement_target"
  | "placement_role"
  | "behavioral"
  | null;

export type ResumeHighlights = {
  skills?: string[];
  projects?: string[];
  education?: string[];
  internships?: string[];
};

export type ToggleListKey =
  | "focus_skills"
  | "focus_projects"
  | "technical_areas"
  | "project_aspects";

export type GoalDiscoveryProps = {
  options: GoalOption[];
  preferences: PreparationPreferences | null | undefined;
  suggestedSkills: string[];
  suggestedProjects: string[];
  suggestedRoles?: string[];
  suggestedTechnicalAreas?: string[];
  projectOptions?: GoalOption[];
  projectAspectOptions?: GoalOption[];
  resumeHighlights?: ResumeHighlights;
  nextGoalFollowup?: FollowupStep | string | null;
  followupsComplete?: boolean;
  phase: string;
  showGoalMenu: boolean;
  goalsReady: boolean;
  pending?: boolean;
  confirmPending?: boolean;
  confirmError?: string | null;
  onSaveInterests: (interests: string[]) => void;
  onSaveDetails: (patch: Partial<PreparationPreferences>) => void;
  onConfirmGoals: () => void;
  onConfirmAndStart: () => void;
};
