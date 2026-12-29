import type { ProfileReview } from "./user";

export interface ConversationSummary {
  id: string;
  title: string;
  reason?: string;
  message_count?: number;
  updated_at?: string | null;
  created_at?: string | null;
  archived_at?: string | null;
  active?: boolean;
}

export interface VaultItem {
  id: string;
  category: string;
  title: string;
  details?: Record<string, string>;
  source?: string;
}

export interface ResumeSyncResult {
  items_created: { id: string; category: string; title: string }[];
  items_skipped?: number | { title: string; category?: string; reason?: string }[];
  items_skipped_detail?: { title: string; category?: string; reason?: string }[];
  conversation_id?: string | null;
  conversation_started?: boolean;
  enrichment_candidates?: {
    title: string;
    category: string;
    existing_id: string;
    existing_title?: string;
    proposed_details?: Record<string, string>;
    reason?: string;
  }[];
  uncertain_matches?: {
    title: string;
    category: string;
    existing_id: string;
    existing_title?: string;
    reason?: string;
  }[];
  items_failed?: { title: string; reason?: string }[];
  counts?: {
    created: number;
    skipped: number;
    enrichment_candidates: number;
    uncertain_matches: number;
    failed: number;
  };
  s3_key?: string;
  mode?: string;
  welcome_seeded?: boolean;
  reused_stored_resume?: boolean;
}

export interface VaultDuplicatePair {
  category: string;
  reason: string;
  match: string;
  suggested_keep: "a" | "b";
  a: {
    id: string;
    title: string;
    source?: string;
    details?: Record<string, string>;
    detail_count?: number;
  };
  b: {
    id: string;
    title: string;
    source?: string;
    details?: Record<string, string>;
    detail_count?: number;
  };
}

export interface PreparationPreferences {
  interests: string[];
  target_role?: string | null;
  technical_areas?: string[];
  focus_skills?: string[];
  focus_projects?: string[];
  project_aspects?: string[];
  placement_target?: string | null;
  experience_level?: string | null;
  behavioral_goals?: string | null;
  confirmed?: boolean;
}

export interface GoalOptionCard {
  id: string;
  label: string;
  subtitle?: string;
  technologies?: string[];
}

export interface ConversationStarter {
  id: string;
  label: string;
  description: string;
}

export interface OnboardingState {
  messages: { role: string; content: string; created_at?: string; message_id?: string }[];
  conversation_id?: string | null;
  conversation_title?: string | null;
  conversations?: ConversationSummary[];
  vault_items: VaultItem[];
  onboarding_complete?: boolean;
  onboarding_finished?: boolean;
  onboarding_completed_at?: string | null;
  missing_categories?: string[];
  phase?: "profile" | "goals" | "ready";
  show_goal_menu?: boolean;
  preparation_preferences?: PreparationPreferences;
  goal_interest_options?: { id: string; label: string }[];
  suggested_skills?: string[];
  suggested_projects?: string[];
  suggested_roles?: string[];
  suggested_technical_areas?: string[];
  project_options?: GoalOptionCard[];
  project_aspect_options?: { id: string; label: string }[];
  resume_highlights?: {
    skills?: string[];
    projects?: string[];
    education?: string[];
    internships?: string[];
  };
  next_goal_followup?: string | null;
  followups_complete?: boolean;
  optional_categories?: boolean;
  candidate_background?: {
    field_family?: string;
    education_titles?: string[];
    skill_titles?: string[];
    project_titles?: string[];
    suggested_prep_topics?: string[];
    role_hints?: string[];
  };
  suggested_prep_topics?: string[];
  coach_context?: Record<string, unknown>;
  recommended_tracks?: { track_type: string; subject: string }[];
  preparation_summary?: string;
  goals_ready?: boolean;
  conversation_mode?: string | null;
  show_starters?: boolean;
  conversation_starters?: ConversationStarter[];
  has_resume_welcome?: boolean;
  profile_review?: ProfileReview;
}

export interface StartInterviewOffer {
  subject: string;
  track_type?: string;
  reason?: string;
}

export interface ChatResult {
  reply: string;
  items_created: { id: string; category: string; title: string }[];
  items_updated?: { id: string; category: string; title: string }[];
  onboarding_complete: boolean;
  phase?: "profile" | "goals" | "ready";
  show_goal_menu?: boolean;
  preparation_preferences?: PreparationPreferences;
  conversation_mode?: string | null;
  show_starters?: boolean;
  offer_start_interview?: StartInterviewOffer | null;
}
