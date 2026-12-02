import type { PreparationPreferences } from "./onboarding";

export type ProfileItemStatus =
  | "confirmed"
  | "needs_clarification"
  | "not_assessed";

export interface ProfileReviewItem {
  item_id: string;
  category: string;
  title: string;
  status: ProfileItemStatus;
  reason: string;
  user_set?: boolean;
}

export type RoadmapCompletion = "not_started" | "in_progress" | "completed";

export type NextActionKind =
  | "resume_session"
  | "clarify_profile"
  | "create_track"
  | "practise_weakness"
  | "recommend_track";

export interface RoadmapStep {
  id: string;
  title: string;
  why: string;
  topics: string[];
  practise: string;
  track_type: string;
  subject: string;
  action_label: string;
  stage?: number;
  completion?: RoadmapCompletion;
}

export interface NextAction {
  kind?: NextActionKind;
  title: string;
  reason?: string;
  track_type?: string;
  subject?: string;
  step_id?: string;
  action_label?: string;
  reuse_existing?: boolean;
  session_id?: string;
  track_id?: string;
  item_id?: string;
  href?: string | null;
}

export interface ProfileReview {
  summary: string;
  summary_user_edit?: string | null;
  item_statuses: ProfileReviewItem[];
  needs_clarification?: ProfileReviewItem[];
  not_assessed?: ProfileReviewItem[];
  confirmed?: ProfileReviewItem[];
  roadmap: RoadmapStep[];
  next_action?: NextAction | null;
  selected_next_track_id?: string | null;
  preparation_summary?: string;
  goal_labels?: string[];
  vault_fingerprint?: string;
  generated_at?: string | null;
}

export interface User {
  id: string;
  email: string;
  name: string;
  picture_url: string | null;
  professional_title?: string;
  introduction?: string;
  skills?: string[];
  education?: string;
  onboarding_completed?: boolean;
  onboarding_completed_at?: string | null;
  is_admin?: boolean;
  /** Access facts decided by the backend (never derived in the UI). */
  is_paid?: boolean;
  onboarding_access?: "default" | "allowed" | "blocked";
  may_use_admin_keys?: boolean;
  onboarding_uses_admin_keys?: boolean;
  preparation_preferences?: PreparationPreferences;
  recommended_tracks?: { track_type: string; subject: string }[];
  profile_review?: ProfileReview;
}

export interface ProfileUpdate {
  name?: string;
  professional_title?: string;
  introduction?: string;
  education?: string;
  picture_url?: string | null;
  skills?: string[];
}
