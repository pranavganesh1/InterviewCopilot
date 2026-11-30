import pathlib

base = pathlib.Path('/Users/saicharanbk/.local/share/opencode/worktree/0f9eaa/ensemble-interviewcopilot-interviewcopilot-hardening#rcckde-frontend-decomposer/frontend/src/features/onboarding')
src = (base / 'useOnboardingState.ts').read_text().splitlines()
block = '\n'.join(src[323:394])  # lines 324..394

header = '''import { useMemo } from "react";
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
  pendingUser: { content: string; status: "sending" | "failed" } | null;
  emptyFallback: string | null;
  finished: boolean;
  showStartersOverride: boolean;
  uploadData: ResumeSyncResult | undefined;
}

/** Pure view-model projection of the onboarding state. */
export function useOnboardingDerived(args: Args) {
  const {
    state,
    chat,
    starter,
    saveGoals,
    pendingUser,
    emptyFallback,
    finished,
    showStartersOverride,
    upload,
  } = {
    state: { data: args.stateData },
    chat: { isPending: args.chatPending },
    starter: { isPending: args.starterPending },
    saveGoals: { isPending: args.saveGoalsPending },
    pendingUser: args.pendingUser,
    emptyFallback: args.emptyFallback,
    finished: args.finished,
    showStartersOverride: args.showStartersOverride,
    upload: { data: args.uploadData },
  };

'''

footer = '''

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
'''

(base / 'useOnboardingDerived.ts').write_text(header + block + footer)

call = '''  const derived = useOnboardingDerived({
    stateData: state.data,
    chatPending: chat.isPending,
    starterPending: starter.isPending,
    saveGoalsPending: saveGoals.isPending,
    pendingUser,
    emptyFallback,
    finished: state.data?.onboarding_finished === true,
    showStartersOverride,
    uploadData: upload.data,
  });
  const {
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
  } = derived;

'''

newlines = src[:323] + [call] + src[394:]
state = '\n'.join(newlines)
state = state.replace('import { useMemo, useRef, useState } from "react";', 'import { useMemo, useRef, useState } from "react";')
state = state.replace(
    'import { useOnboardingMutations } from "./useOnboardingMutations";',
    'import { useOnboardingMutations } from "./useOnboardingMutations";\nimport { useOnboardingDerived } from "./useOnboardingDerived";',
)
for imp in [
    '  DEFAULT_STARTERS,\n',
    '  getSuggestedReplies,\n',
    '  profileCompleteness,\n',
    '  buildMessages,\n',
]:
    state = state.replace(imp, '')
(base / 'useOnboardingState.ts').write_text(state)
print('derived', len((base / 'useOnboardingDerived.ts').read_text().splitlines()))
print('state', len(state.splitlines()))
