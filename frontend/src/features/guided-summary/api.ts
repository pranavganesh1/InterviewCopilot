import { ApiError, api } from "../../lib/api";

export interface GuidedConcept {
  name: string;
  confidence_band: "low" | "medium" | "high";
  confidence_pct: number;
  strengths: string[];
  gaps: string[];
}

export interface GuidedSummary {
  concepts: GuidedConcept[];
}

export async function fetchGuidedSummary(sessionId: string): Promise<GuidedSummary | null> {
  try {
    return await api<GuidedSummary>(`/sessions/${sessionId}/summary`);
  } catch (err) {
    if (err instanceof ApiError) return null;
    throw err;
  }
}
