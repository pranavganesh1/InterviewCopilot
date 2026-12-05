import { useMemo } from "react";
import type { OnboardingState, ResumeSyncResult } from "../../lib/api";
import {
  buildMessages,
  DEFAULT_STARTERS,
  getSuggestedReplies,
  profileCompleteness,
} from "./helpers";

interface Args {
  stateData: OnboardingState | undefined;
  chatPending: boolean;
  starterPending: boolean;
  saveGoalsPending: boolean;
  finishPending: boolean;
  busy: boolean;
  pendingUser: { content: string; status: "sending" | "failed" } | null;
  emptyFallback: string | null;
  finished: boolean;
  showStartersOverride: boolean;
  uploadData: ResumeSyncResult | undefined;
  chatError: unknown;
  starterError: unknown;
  saveGoalsError: unknown;
}

/** Pure view-model projection of the onboarding state. */
export function useOnboardingDerived(args: Args) {
  const {
    stateData,
    chatPending,
    starterPending,
    saveGoalsPending,
    finishPending,
    busy,
    pendingUser,
    emptyFallback,
    finished,
    showStartersOverride,
    uploadData,
    chatError,
    starterError,
    saveGoalsError,
  } = args;
  const state = { data: stateData };

  const vaultItems = state.data?.vault_items ?? [];
  const missing =
    state.data?.missing_categories ??
    (() => {
      const cats = new Set(vaultItems.map((v) => v.category));
      return (["project", "skill", "education"] as const).filter((c) => !cats.has(c));
    })();
  const phase = state.data?.phase ?? (missing.length === 0 ? "goals" : "profile");
  const prefs = state.data?.preparation_preferences;
  const goalsReady = state.data?.goals_ready === true || Boolean(prefs?.confirmed);
  const showGoalMenu = state.data?.show_goal_menu === true || phase === "goals";
  const canStartPreparing =
    !finished && (prefs?.interests?.length ?? 0) > 0 && !finishPending;

  const starters = state.data?.conversation_starters?.length
    ? state.data.conversation_starters
    : DEFAULT_STARTERS;
  const hasCandidateReplied = (state.data?.messages ?? []).some(
    (message) => message.role === "user",
  );
  const canShowStarters =
    !finished &&
    !hasCandidateReplied &&
    (state.data?.show_starters === true ||
      state.data?.has_resume_welcome === true ||
      vaultItems.length > 0);
  const startersVisible = canShowStarters && showStartersOverride;

  // getSuggestedReplies is pure; depending on the state snapshot itself keeps
  // the memo honest without changing the values it derives.
  const suggestedReplies = useMemo(
    () => getSuggestedReplies(stateData),
    [stateData],
  );

  const baseMessages = state.data?.messages ?? [];
  const messages = buildMessages({
    baseMessages,
    pendingUser,
    emptyFallback,
    chatPending,
    starterPending,
    saveGoalsPending,
    finished,
  });

  const coachMood: "thinking" | "happy" | "idle" = busy
    ? "thinking"
    : finished
      ? "happy"
      : "idle";
  const coachError =
    chatError instanceof Error
      ? chatError
      : starterError instanceof Error
        ? starterError
        : saveGoalsError instanceof Error
          ? saveGoalsError
          : null;

  const { percent: profilePercent, nextHint } = profileCompleteness(
    vaultItems,
    state.data?.has_resume_welcome === true,
  );
  const showQuickChips =
    (messages.length === 0 || startersVisible || suggestedReplies.length > 0) && !busy;
  const hasResumeSignal =
    state.data?.has_resume_welcome === true ||
    vaultItems.some((i) => (i.source || "").includes("resume")) ||
    Boolean(uploadData);

  return {
    vaultItems,
    missing,
    finished,
    phase,
    prefs,
    goalsReady,
    showGoalMenu,
    canStartPreparing,
    starters,
    canShowStarters,
    startersVisible,
    suggestedReplies,
    baseMessages,
    messages,
    coachMood,
    coachError,
    profilePercent,
    nextHint,
    showQuickChips,
    hasResumeSignal,
  };
}
