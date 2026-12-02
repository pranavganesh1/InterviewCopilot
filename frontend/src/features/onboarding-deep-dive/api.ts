import { api } from "../../lib/api";

export interface DeepDiveStatus {
  prompt: "show" | "hidden";
  active_run: {
    run_id: string;
    progress: { done: number; total: number };
    current_item_title: string | null;
  } | null;
}

export interface DeepDiveStart {
  run_id: string;
  conversation_id: string;
  first_message: string;
}

export function fetchDeepDiveStatus() {
  return api<DeepDiveStatus>("/onboarding/deep-dive/status");
}

export function startDeepDive() {
  return api<DeepDiveStart>("/onboarding/deep-dive/start", { method: "POST" });
}

export function skipDeepDive() {
  return api<DeepDiveStatus>("/onboarding/deep-dive/skip", { method: "POST" });
}

export function dismissDeepDivePrompt() {
  return api<DeepDiveStatus>("/onboarding/deep-dive/dismiss-prompt", { method: "POST" });
}
