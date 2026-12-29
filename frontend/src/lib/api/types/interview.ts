import type { ReportDiagnostics } from "./assessment";

export interface CareerConceptEvidence {
  concept: string;
  status?: string;
  evidence_label?: string;
  times_asked?: number;
  last_coverage?: string | null;
  trend?: string[];
  missing_concepts?: string[];
  evidence?: {
    session_id?: string;
    turn_index?: number;
    coverage?: string;
  }[];
}

export interface CompetencyEvidenceRow {
  competency: string;
  assessment?: string | null;
  evidence_kind?: string;
  evidence_source?: string;
  track_id?: string | null;
  track_subject?: string | null;
  times_asked?: number | null;
  last_coverage?: string | null;
  trend?: string[];
  evidence?: {
    session_id?: string;
    turn_index?: number;
    coverage?: string;
  }[];
  freshness?: { note?: string; session_ids?: string[] };
}

export interface KnowledgeGapsBucket {
  demonstrated_weaknesses?: {
    concept?: string;
    status?: string;
    times_asked?: number;
    last_coverage?: string | null;
    evidence_kind?: string;
  }[];
  needs_improvement?: {
    concept?: string;
    status?: string;
    times_asked?: number;
    last_coverage?: string | null;
    evidence_kind?: string;
  }[];
  insufficient_evidence?: {
    concept?: string;
    status?: string;
    evidence_kind?: string;
  }[];
  not_assessed?: string[];
  unverified_claims?: string[];
  claimed_skills_without_interview?: string[];
  by_track?: {
    track_id?: string;
    track_subject?: string;
    demonstrated_weaknesses?: string[];
    not_assessed?: string[];
    scope?: string;
  }[];
  policy?: {
    unknown_is_not_weak?: boolean;
    claims_are_not_proof?: boolean;
    note?: string;
  };
}

export interface ProjectIntelligence {
  projects?: {
    documentation_gaps?: string[];
    documentation_status?: string;
    name?: string;
    technologies?: string[] | string | null;
    contribution?: string | null;
    architecture?: string | null;
    outcomes?: string | null;
    needs_clarification?: string[];
    discussion_ready?: boolean;
    evidence_kind?: string;
  }[];
  internships?: {
    title?: string;
    details?: Record<string, string>;
    documentation_gaps?: string[];
    documentation_status?: string;
  }[];
  source?: string;
  note?: string;
}

export interface TurnEvaluation {
  coverage: "none" | "partial" | "good" | "excellent";
  strengths: string[];
  gaps: string[];
  expected_answer_explanation?: string;
  corrected_code?: string;
  time_complexity?: string;
  space_complexity?: string;
}

export interface Turn {
  turn_index: number;
  question_area: string;
  question: string;
  question_type?:
    | "coding"
    | "conceptual"
    | "behavioral"
    | "mcq"
    | "code_read"
    | "case_study"
    | "numeric"
    | null;
  options?: string[];
  code_snippet?: string;
  scenario?: string;
  unit?: string;
  objective?: string;
  origin?: string;
  probe_label?: string;
  project_name?: string;
  correct_index?: number;
  explanation?: string;
  answer: string | null;
  assisted?: boolean;
  assistance_level?: number;
  assistance_events?: {
    assistance_event_id: string;
    level: number;
    assistance_type: string;
    content: string;
    created_at: string;
  }[];
  evaluation?: TurnEvaluation | null;
}

export interface AssistanceResult {
  session_id: string;
  turn_index: number;
  assistance: {
    assistance_event_id: string;
    level: number;
    assistance_type: string;
    content: string;
  };
  assistance_level: number;
  max_level: number;
}

export interface TurnResult {
  completed: boolean;
  evaluation: TurnEvaluation;
  turn?: Turn;
}

export interface QuestionAssessment {
  turn_index: number;
  turn_id?: string | null;
  /** Older reports predate the server's explicit assessment and assistance flags. */
  assessed?: boolean;
  assisted?: boolean;
  assistance_level?: number;
  coverage: string;
  observation: string;
  evidence_excerpt: string;
  excerpt_start?: number | null;
  excerpt_end?: number | null;
  question?: string;
  answer?: string;
  strengths?: string[];
  gaps?: string[];
  expected_answer_explanation?: string;
  corrected_code?: string;
  time_complexity?: string;
  space_complexity?: string;
  score?: number | null;
  coverage_pct?: number | null;
  /** false when coding answer was reviewed statically (never run). */
  executed?: boolean | null;
  review_label?: string;
  chosen_option?: string;
  correct_option?: string;
  explanation?: string;
  code_snippet?: string;
  scenario?: string;
  expected_value?: number;
  unit?: string;
}

export interface ReportContent {
  report_version: number;
  session_mode: string;
  summary_overview: string;
  coverage_status: string;
  length_policy_version?: string | null;
  stop_reason?: string | null;
  question_ceiling?: number | null;
  practice_label?: string;
  persona_id?: string;
  persona_name?: string;
  question_assessments: QuestionAssessment[];
  competency_assessments: {
    competency_name: string;
    assessment_status: string;
    level: string | null;
    observation: string;
    confidence: string;
  }[];
  strengths: string[];
  improvement_areas: string[];
  unassessed_topics: string[];
  recommendations: string[];
  /** Present when any coding answer was assessed without execution. */
  coding_review_note?: string;
  diagnostics?: ReportDiagnostics;
}

export interface Report {
  id: string;
  session_id: string;
  content: ReportContent;
  overall_score?: number | null;
  performance_level?: string;
  questions_attempted?: number;
  max_turns?: number;
  /** Decided by the backend: ready | pending (re-queued) | needs_key (no usable model). */
  status?: "ready" | "pending" | "needs_key";
  created_at: string;
  habits?: {
    pattern: string;
    occurrences: number;
    opportunities: number;
    rate: number;
  }[];
}
