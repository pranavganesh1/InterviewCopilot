import pathlib

base = pathlib.Path('/Users/saicharanbk/.local/share/opencode/worktree/0f9eaa/ensemble-interviewcopilot-interviewcopilot-hardening#rcckde-frontend-decomposer/frontend/src/features/onboarding')
src = (base / 'useOnboardingState.ts').read_text().splitlines()
block = '\n'.join(src[140:398])

header = '''import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  ApiError,
  api,
  type ChatResult,
  type OnboardingState,
  type PreparationPreferences,
  type ResumeSyncResult,
  type StartInterviewOffer,
} from "../../lib/api";
import { useAuth } from "../../context/AuthContext";
import { syncSummary } from "../../lib/resumeSync";
import {
  CHAT_TIMEOUT_MS,
  coachErrorCopy,
  EMPTY_REPLY_FALLBACK,
  RESUME_HINTS,
  setDocumentTitle,
} from "./helpers";

interface Args {
  qc: ReturnType<typeof import("@tanstack/react-query").useQueryClient>;
  pushToast: (kind: "info" | "success" | "error", title: string, detail?: string) => void;
  bumpActivity: () => void;
  setFailedMessage: (value: string | null) => void;
  setPendingUser: (value: { content: string; status: "sending" | "failed" } | null) => void;
  setStillThinking: (value: boolean) => void;
  setErrorBanner: (value: string | null) => void;
  setRetryCountdown: (value: number | null) => void;
  setEmptyFallback: (value: string | null) => void;
  setInput: (value: string) => void;
  setVaultChips: (value: { id: string; title: string }[]) => void;
  setNudge: (value: { text: string; chips: string[] } | null) => void;
  setShowStartersOverride: (value: boolean) => void;
  setHistoryAnchor: (value: number | null) => void;
  setStartOffer: (value: StartInterviewOffer | null) => void;
  getStartOffer: () => StartInterviewOffer | null;
  autoRetryRef: { current: { message: string; messageId: string; used: boolean } | null };
  countdownTimerRef: { current: number | null };
  startOfferSeenRef: { current: boolean };
  stickToBottomRef: { current: boolean };
  textareaRef: { current: HTMLTextAreaElement | null };
}

export function useOnboardingMutations(deps: Args) {
  const navigate = useNavigate();
  const { refresh } = useAuth();
  const {
    qc,
    pushToast,
    bumpActivity,
    setFailedMessage,
    setPendingUser,
    setStillThinking,
    setErrorBanner,
    setRetryCountdown,
    setEmptyFallback,
    setInput,
    setVaultChips,
    setNudge,
    setShowStartersOverride,
    setHistoryAnchor,
    setStartOffer,
    autoRetryRef,
    countdownTimerRef,
    startOfferSeenRef,
    stickToBottomRef,
    textareaRef,
  } = deps;

'''

block = block.replace('!startOffer', '!deps.getStartOffer()')

footer = '''

  return {
    chat,
    starter,
    saveGoals,
    upload,
    uploadError,
    uploadHints,
    confirmGoals,
    finish,
  };
}
'''

(base / 'useOnboardingMutations.ts').write_text(header + block + footer)

call = '''  const mutations = useOnboardingMutations({
    qc,
    pushToast,
    bumpActivity,
    setFailedMessage,
    setPendingUser,
    setStillThinking,
    setErrorBanner,
    setRetryCountdown,
    setEmptyFallback,
    setInput,
    setVaultChips,
    setNudge,
    setShowStartersOverride,
    setHistoryAnchor,
    setStartOffer,
    getStartOffer: () => startOffer,
    autoRetryRef,
    countdownTimerRef,
    startOfferSeenRef,
    stickToBottomRef,
    textareaRef,
  });
  const { chat, starter, saveGoals, upload, uploadError, uploadHints, confirmGoals, finish } =
    mutations;

  function pickResume(file: File | undefined | null) {
    if (!file || upload.isPending) return;
    setResumeFile(file);
    upload.mutate(file);
  }

'''

newlines = src[:140] + [call] + src[398:]
state = '\n'.join(newlines)
state = state.replace(
    'import { useOnboardingToasts } from "./useOnboardingToasts";',
    'import { useOnboardingToasts } from "./useOnboardingToasts";\nimport { useOnboardingMutations } from "./useOnboardingMutations";',
)
for imp in [
    '  type ChatResult,\n',
    '  type PreparationPreferences,\n',
    '  type ResumeSyncResult,\n',
    'import { syncSummary } from "../../lib/resumeSync";\n',
    '  CHAT_TIMEOUT_MS,\n',
    '  coachErrorCopy,\n',
    '  EMPTY_REPLY_FALLBACK,\n',
    '  RESUME_HINTS,\n',
    '  setDocumentTitle,\n',
]:
    state = state.replace(imp, '')
(base / 'useOnboardingState.ts').write_text(state)
print('mutation lines', len((base / 'useOnboardingMutations.ts').read_text().splitlines()))
print('state lines', len(state.splitlines()))
