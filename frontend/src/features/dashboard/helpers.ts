import type { AssessmentSummary, Track } from "../../lib/api";

export const TYPE_LABELS: Record<string, string> = {
  topic: "Topic",
  role: "Role",
  company_jd: "Company + JD",
};

export const DEFAULT_MAX_QUESTIONS = 15;
export const SUBJECT_MAX = 255;
export const COMPANY_MAX = 255;
export const JD_MAX = 20000;

export const TOPIC_CHIPS = [
  "Data Structures & Algorithms",
  "DBMS",
  "Operating Systems",
  "Computer Networks",
  "Python",
  "Java",
  "SQL",
  "Electronics",
  "Pharmacology",
  "World History",
];

export const ROLE_CHIPS = [
  "Backend Intern",
  "Frontend Developer",
  "Data Analyst",
  "DevOps Engineer",
  "Software Engineer",
  "QA Engineer",
];

export type SortKey = "newest" | "oldest" | "highest_score";

export function trackDescription(t: Track) {
  if (t.company) return `${t.company} · preparation track`;
  if (t.track_type === "topic") {
    return `${t.subject} fundamentals and problem solving.`;
  }
  if (t.track_type === "role") {
    return `Interview prep focused on the ${t.subject} role.`;
  }
  return "Preparation track with interviews, feedback, and progression.";
}

export function formatDate(iso: string) {
  try {
    return new Date(iso).toLocaleDateString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

export function scoreDelta(assessments: AssessmentSummary[]): string | null {
  const scored = assessments
    .filter((a) => a.overall_score != null)
    .slice()
    .sort(
      (a, b) =>
        new Date(a.created_at).getTime() - new Date(b.created_at).getTime(),
    );
  if (scored.length < 2) return null;
  const mid = Math.floor(scored.length / 2);
  const older = scored.slice(0, mid);
  const newer = scored.slice(mid);
  const avg = (xs: AssessmentSummary[]) =>
    xs.reduce((s, a) => s + (a.overall_score ?? 0), 0) / xs.length;
  const delta = Math.round(avg(newer) - avg(older));
  if (delta === 0) return "0%";
  return `${delta > 0 ? "+" : ""}${delta}%`;
}
