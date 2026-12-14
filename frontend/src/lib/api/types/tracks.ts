export interface Track {
  id: string;
  track_type: string;
  subject: string;
  company: string | null;
  status: string;
  brief_status?: "authoring" | "ready" | "failed" | "needs_key";
  graph_status?: string;
  /** What the user can do about a stalled track, decided by the backend. */
  recovery?: "retry" | "add_key" | null;
  archived?: boolean;
  archived_at?: string | null;
  created_at: string;
  brief_version?: number;
}

export interface BankQuestion {
  area: string;
  question: string;
  difficulty: "foundational" | "intermediate" | "advanced";
  type: "coding" | "conceptual" | "behavioral";
  expected_answer_sketch: string;
}

export interface BriefContent {
  summary: string;
  question_bank: BankQuestion[];
  preparation_plan: string[];
  competencies: { name: string; description: string; importance: string }[];
  question_areas: { topic: string; guidance: string }[];
  candidate_angle_notes: string;
  clarification_message?: string;
}

export interface OpenSession {
  id: string;
  mode: string;
  status: string;
  question_index: number;
  max_turns: number;
  answered_count: number;
  created_at?: string | null;
  duration_minutes?: number | null;
}

export interface OpenSessionRow {
  session_id: string;
  track_id: string;
  track_subject: string;
  mode: string;
  status: string;
  question_index: number;
  max_turns: number;
  answered_count: number;
  created_at?: string | null;
  duration_minutes?: number | null;
}

export interface Progression {
  track_id: string;
  strict_completed: number;
  guided_state: string;
  guided_available?: boolean;
}

export interface SessionInfo {
  id: string;
  track_id: string;
  mode: string;
  status: string;
  max_turns?: number;
  length_policy_version?: string | null;
  question_ceiling?: number | null;
  competencies_scheduled?: number | null;
  competencies_with_coverage?: number | null;
  competencies_with_sufficient_evidence?: number | null;
  stop_reason?: string | null;
  duration_minutes: number;
  created_at: string;
  practice_label?: string;
  persona_id?: string;
  persona_name?: string;
  domain_profile?: {
    category?: string | null;
    uses_code?: boolean;
    uses_math?: boolean;
    allowed_types?: string[];
  } | null;
}
