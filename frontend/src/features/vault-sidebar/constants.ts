import type { QueryClient } from "@tanstack/react-query";

/** Categories accepted by POST /vault/items (backend ITEM_CATEGORIES_SET). */
export const MANUAL_CATEGORIES = [
  "skill",
  "project",
  "education",
  "internship",
  "achievement",
  "other",
] as const;

export type ManualCategory = (typeof MANUAL_CATEGORIES)[number];

export const PROJECT_DETAIL_KEYS = [
  "purpose",
  "technologies",
  "architecture",
  "contribution",
  "impact",
  "challenges",
  "decisions",
  "achievements",
  "unlisted_notes",
  "outcome",
  "features",
] as const;

export const PROJECT_FIELD_LABELS: Record<string, string> = {
  purpose: "Problem",
  architecture: "Methods",
  technologies: "Tools",
  tools: "Tools",
  dataset: "Dataset",
  data: "Dataset",
  outcome: "Outcome",
  contribution: "Your contribution",
  impact: "Impact",
  challenges: "Challenges",
  decisions: "Key decisions",
  achievements: "Achievements",
  unlisted_notes: "Notes",
  features: "Features",
};

export type ProfileTab =
  | "skills"
  | "projects"
  | "education"
  | "experience"
  | "achievements"
  | "resume";

export function invalidateVaultQueries(qc: QueryClient): void {
  qc.invalidateQueries({ queryKey: ["onboarding-state"] });
  qc.invalidateQueries({ queryKey: ["vault-items"] });
  qc.invalidateQueries({ queryKey: ["profile-review"] });
}
