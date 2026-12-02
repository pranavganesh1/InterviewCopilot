import { ApiError, type VaultItem } from "../../lib/api";
import { PROJECT_FIELD_LABELS, type ProfileTab } from "./constants";

export function techList(item: VaultItem): string[] {
  const raw =
    item.details?.technologies ||
    item.details?.tools ||
    item.details?.stack ||
    "";
  return String(raw)
    .split(/[,|/]/)
    .map((t) => t.trim())
    .filter(Boolean);
}

export function summaryLine(item: VaultItem): string {
  const d = item.details || {};
  return String(d.purpose || d.outcome || d.contribution || d.features || "").trim();
}

export function labelledProjectRows(
  item: VaultItem,
): { label: string; value: string }[] {
  const d = item.details || {};
  const rows: { label: string; value: string }[] = [];
  const order = [
    "purpose",
    "architecture",
    "technologies",
    "tools",
    "dataset",
    "data",
    "outcome",
    "contribution",
    "features",
  ];
  const seen = new Set<string>();
  for (const key of order) {
    const value = String(d[key] || "").trim();
    if (!value) continue;
    const label = PROJECT_FIELD_LABELS[key] || key;
    if (seen.has(label)) continue;
    seen.add(label);
    rows.push({ label, value });
  }
  return rows;
}

export function groupItems(items: VaultItem[]) {
  const skills = items.filter((i) => i.category === "skill");
  const projects = items.filter((i) => i.category === "project");
  const education = items.filter((i) => i.category === "education");
  const experience = items.filter((i) =>
    ["internship", "experience"].includes((i.category || "").toLowerCase()),
  );
  const achievements = items.filter(
    (i) => (i.category || "").toLowerCase() === "achievement",
  );
  return { skills, projects, education, experience, achievements };
}

export function educationFields(item: VaultItem) {
  const d = item.details || {};
  return {
    institution: String(d.institution || d.school || "").trim(),
    degree: String(d.degree || d.field || item.title).trim(),
    dates: String(d.dates || d.year || d.period || "").trim(),
  };
}

export function experienceFields(item: VaultItem) {
  const d = item.details || {};
  return {
    org: String(d.organization || d.company || d.employer || "").trim(),
    role: String(d.role || d.title || item.title).trim(),
    dates: String(d.dates || d.period || d.year || "").trim(),
    summary: String(d.contribution || d.outcome || d.description || "").trim(),
  };
}

export function achievementDetail(item: VaultItem): string {
  const d = item.details || {};
  return String(d.description || d.outcome || d.impact || "").trim();
}

export function buildTabs(counts: {
  skills: number;
  projects: number;
  education: number;
  experience: number;
  achievements: number;
}): { id: ProfileTab; label: string; count: number }[] {
  return [
    { id: "skills", label: "Skills", count: counts.skills },
    { id: "projects", label: "Projects", count: counts.projects },
    { id: "education", label: "Education", count: counts.education },
    { id: "experience", label: "Experience", count: counts.experience },
    { id: "achievements", label: "Achievements", count: counts.achievements },
    { id: "resume", label: "Resume", count: 0 },
  ];
}

export function createErrorText(
  error: unknown,
  isError: boolean,
): string | null {
  if (error instanceof ApiError || error instanceof Error) return error.message;
  return isError ? "Could not add this vault item." : null;
}
