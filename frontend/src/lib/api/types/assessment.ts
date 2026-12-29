export interface AssessmentSummary {
  report_id: string;
  session_id: string;
  track_id: string;
  track_subject: string;
  created_at: string;
  session_mode: string;
  coverage_status: string;
  overall_score: number | null;
  questions_attempted: number;
  max_turns: number;
  length_policy_version?: string | null;
  status: string;
  track_archived?: boolean;
  summary_overview: string;
  strengths: string[];
  improvement_areas: string[];
}

export interface AssessmentsDashboard {
  dashboard: {
    completed_interviews: number;
    average_score: number | null;
    total_questions_attempted: number;
    strongest_skills: string[];
    skills_needing_improvement: string[];
    recommended_topics: string[];
  };
  assessments: AssessmentSummary[];
}

export interface ReadinessClaim {
  claim: string;
  excerpt: string;
  category: string;
  status: "clear" | "add_detail" | "be_ready";
  status_reason?: string;
  questions: string[];
  tips: string[];
  stronger_phrasing?: string;
}

export interface ReadinessItem {
  vault_item_id: string;
  category: string;
  title: string;
  claims: ReadinessClaim[];
}

export interface ReadinessResult {
  disclaimer: string;
  empty: boolean;
  empty_hint?: string;
  content_hash?: string;
  cached?: boolean;
  summary: { clear: number; add_detail: number; be_ready: number };
  items: ReadinessItem[];
  consistency_hints: { message: string; related_item_ids: string[] }[];
  claim_seeds: {
    vault_item_id: string;
    claim: string;
    excerpt?: string;
    title?: string;
  }[];
}

export interface TrackWeaknesses {
  track_id: string;
  has_data: boolean;
  weak: { concept: string; status: string; last_coverage?: string | null }[];
  improving: { concept: string; status: string; last_coverage?: string | null }[];
  mastered: { concept: string; status: string; last_coverage?: string | null }[];
  top_weak: { concept: string; status: string; last_coverage?: string | null }[];
  recommended_practice: {
    concept: string;
    status: string;
    study_topics: string[];
    practice_themes: string[];
  }[];
}

export interface ReportDiagnostics {
  independent_retests?: string[];
  identified_weaknesses: {
    concept: string;
    status: string;
    evidence: { session_id?: string; turn_index?: number; coverage?: string }[];
    missing_concepts: string[];
  }[];
  strengths: { concept: string; last_coverage?: string | null; trend?: string[] }[];
  area_score_history: { session_id: string; areas: Record<string, number> }[];
  recommended_practice: {
    concept: string;
    status: string;
    study_topics: string[];
    practice_themes: string[];
  }[];
  project_defense?: {
    projects_assessed?: string[];
    demonstrated?: string[];
    knowledge_gaps?: string[];
    ownership_unclear?: string[];
    has_data?: boolean;
  };
}
