import type {
  CareerConceptEvidence,
  CompetencyEvidenceRow,
  KnowledgeGapsBucket,
  ProjectIntelligence,
} from "./interview";

export interface CareerEvidenceBasis {
  kind: string;
  source?: string;
  project?: string;
  needs_clarification?: string[];
}

export interface CareerIntelligence {
  disclaimer: string;
  career_readiness: {
    level: string;
    summary: string;
    target_role?: string | null;
    discipline?: string;
    evidence_index?: number | null;
    evidence_method?: string | null;
    disclaimer?: string;
    counts?: Record<string, number>;
  };
  strengths: CareerConceptEvidence[];
  improvement_areas: CareerConceptEvidence[];
  developing?: CareerConceptEvidence[];
  not_yet_assessed: string[];
  progress: {
    available: boolean;
    reason?: string;
    comparison_note?: string;
    improving?: string[];
    declining?: string[];
    consistent_strengths?: string[];
    persistent_weaknesses?: string[];
    session_score_trend?: {
      session_id?: string;
      track_subject?: string;
      overall_score?: number | null;
      created_at?: string | null;
    }[];
  };
  recommendations: {
    topic: string;
    why: string;
    evidence: string;
    practice: string;
    expected_outcome?: string;
    evidence_basis?: CareerEvidenceBasis | string;
    track_subject?: string;
    priority?: string;
  }[];
  roadmap: {
    order: number;
    topic?: string;
    reason?: string;
    activity?: string;
    expected_outcome?: string;
    priority?: string;
    evidence_basis?: CareerEvidenceBasis | string;
    track_subject?: string;
    supporting_evidence?: string;
  }[];
  next_actions: {
    kind: string;
    title: string;
    reason?: string;
    action_label?: string;
    href?: string;
    track_id?: string;
  }[];
  project_defense?: {
    projects_assessed?: string[];
    demonstrated?: string[];
    knowledge_gaps?: string[];
    ownership_unclear?: string[];
    has_data?: boolean;
  } | null;
  candidate_overview?: {
    education?: unknown;
    skills?: unknown;
    internships?: unknown;
    projects?: unknown;
    career_goals?: unknown;
  };
  competency_evidence?: CompetencyEvidenceRow[];
  knowledge_gaps?: KnowledgeGapsBucket;
  project_intelligence?: ProjectIntelligence | null;
  integrations?: {
    adaptive_knowledge?: boolean;
    project_defense?: boolean;
    vault_claims?: boolean;
    preparation_preferences?: boolean;
    candidate_intelligence?: boolean;
  };
}
