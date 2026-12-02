import { ApiError, type OnboardingState } from "../../lib/api";

export const NEAR_BOTTOM_PX = 120;
export const TEXTAREA_MAX_LINES = 5;
// Outlive onboarding LLM (~20s) + one failover/overhead without waiting forever.
export const CHAT_TIMEOUT_MS = 55_000;
export const STILL_THINKING_MS = 8_000;
export const IDLE_NUDGE_MS = 45_000;
export const IDLE_NUDGE_SECOND_MS = 120_000;
export const DEDUPE_WINDOW_MS = 2_000;
export const EMPTY_REPLY_FALLBACK =
  "I didn't catch that. Could you say it a different way?";
export const DEFAULT_DOC_TITLE = "InterviewCopilot";

export type ToastKind = "info" | "success" | "error";
export type ToastItem = {
  id: string;
  kind: ToastKind;
  title: string;
  detail?: string;
  actionLabel?: string;
  onAction?: () => void;
  ms: number;
};

/** Indirection keeps impure clock/random reads out of render bodies. */
export function now(): number {
  return Date.now();
}

export function newToastId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
}

export function newMessageId(nowMs: number): string {
  return `m-${nowMs.toString(36)}-${Math.random().toString(36).slice(2, 8)}`;
}

export function setDocumentTitle(title: string): void {
  if (typeof document !== "undefined") document.title = title;
}

export function isNearBottom(
  el: HTMLElement,
  threshold = NEAR_BOTTOM_PX,
): boolean {
  return el.scrollHeight - el.scrollTop - el.clientHeight <= threshold;
}

export function messageKey(role: string, content: string, index: number): string {
  return `${role}:${index}:${content.slice(0, 48)}`;
}

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / (1024 * 1024)).toFixed(1)} MB`;
}

export const RESUME_HINTS: Record<string, string[]> = {
  pdf_unreadable: [
    "Export again from Word/Google Docs as PDF",
    "Remove any password protection",
  ],
  pdf_encrypted: [
    "Export again from Word/Google Docs as PDF",
    "Remove any password protection",
  ],
  no_text: [
    "Use a text-based PDF (not a scanned photo)",
    "Or type projects into the chat instead",
  ],
  empty_file: ["Choose a non-empty PDF file"],
  file_too_large: ["Keep the PDF under 10 MB"],
  unsupported_media_type: ["Only PDF files are accepted"],
};

export const DEFAULT_STARTERS = [
  {
    id: "ai_interview",
    label: "Start AI Interview",
    description: "A friendly warm-up using your resume — one question at a time.",
  },
  {
    id: "explore_projects",
    label: "Explore My Projects",
    description: "Deep-dive a project from your vault with smart follow-ups.",
  },
  {
    id: "test_skills",
    label: "Test My Skills",
    description: "Pick skills from your profile and practise them conversationally.",
  },
  {
    id: "career_goal",
    label: "Set My Career Goal",
    description: "Choose roles, placement focus, and interview preparation goals.",
  },
];

export function coachErrorCopy(err: unknown): {
  kind: "busy" | "network" | "ours";
  text: string;
  retryAfter?: number;
} {
  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return {
      kind: "network",
      text: "You're offline. Reconnect, then try again.",
    };
  }
  if (err instanceof ApiError && err.code === "llm_not_configured") {
    return { kind: "ours", text: err.message };
  }
  if (err instanceof ApiError) {
    const cause = (err.causeCode || "").toLowerCase();
    const retryAfter =
      typeof err.retryAfterSeconds === "number" && err.retryAfterSeconds > 0
        ? Math.min(90, Math.ceil(err.retryAfterSeconds))
        : undefined;
    // Prefer structured cause — do not treat every 503 "temporarily…" as busy.
    if (cause === "rate_limited") {
      return {
        kind: "busy",
        text: "Temporary request limit reached. Please wait a moment.",
        retryAfter: retryAfter ?? 20,
      };
    }
    if (cause === "overloaded") {
      return {
        kind: "busy",
        text: "Temporary service overload. Please wait a moment.",
        retryAfter: retryAfter ?? 20,
      };
    }
    if (cause === "schema_rejected") {
      return {
        kind: "ours",
        text: "The AI returned an invalid response. Tap Try Again — your message was kept.",
      };
    }
    if (cause === "timeout") {
      return {
        kind: "network",
        text: "That reply took too long. Tap Try Again — your message was kept.",
      };
    }
    if (
      cause === "network" ||
      /network|fetch|offline|failed to fetch/i.test(err.message)
    ) {
      return {
        kind: "network",
        text: "Connection lost. Check your network and try again.",
      };
    }
    if (cause === "persistence") {
      return {
        kind: "ours",
        text: "Could not save your reply. Tap Try Again — your message was kept.",
      };
    }
    if (
      cause === "auth_failed" ||
      cause === "model_not_found" ||
      cause === "unknown" ||
      cause === "schema_rejected" ||
      cause
    ) {
      return {
        kind: "ours",
        text:
          cause === "auth_failed"
            ? "AI provider authentication failed. Check server configuration."
            : cause === "unknown" || cause === "schema_rejected"
              ? "Something is wrong on our side. We've logged it. Try again in a moment."
              : err.message ||
              "Something is wrong on our side. We've logged it. Try again in a moment.",
      };
    }
    // Legacy plain-string 503 without cause — only then sniff message text.
    if (/rate|quota|overloaded/i.test(err.message)) {
      return {
        kind: "busy",
        text: "The AI is busy right now.",
        retryAfter: retryAfter ?? 20,
      };
    }
  }
  const raw = err instanceof Error ? err.message : "";
  const errName = err instanceof Error ? err.name : "";
  // Client abort/timeout is not provider overload — show manual retry, no long countdown.
  if (
    /timeout|aborted|timed out|AbortError/i.test(raw) ||
    errName === "TimeoutError" ||
    errName === "AbortError"
  ) {
    return {
      kind: "network",
      text: "That reply took too long. Tap Try Again — your message was kept.",
    };
  }
  return {
    kind: "ours",
    text: "Something is wrong on our side. We've logged it. Try again in a moment.",
  };
}

export type ChatMessage = {
  role: string;
  content: string;
  _local?: boolean;
  _fallback?: boolean;
};

/** Pure projection of server messages + optimistic local messages. */
export function buildMessages(args: {
  baseMessages: { role: string; content: string }[];
  pendingUser: { content: string; status: "sending" | "failed" } | null;
  emptyFallback: string | null;
  chatPending: boolean;
  starterPending: boolean;
  saveGoalsPending: boolean;
  finished: boolean;
}): ChatMessage[] {
  const {
    baseMessages,
    pendingUser,
    emptyFallback,
    chatPending,
    starterPending,
    saveGoalsPending,
    finished,
  } = args;
  const serverHasPendingUser =
    pendingUser &&
    baseMessages.some(
      (m) => m.role === "user" && m.content === pendingUser.content,
    );
  return [
    ...baseMessages,
    ...(pendingUser && !serverHasPendingUser
      ? [{ role: "user", content: pendingUser.content, _local: true }]
      : []),
    ...(emptyFallback && !chatPending
      ? [{ role: "assistant", content: emptyFallback, _fallback: true }]
      : []),
    ...(chatPending || starterPending || saveGoalsPending
      ? [
          {
            role: "pending",
            content: finished
              ? "Updating your profile…"
              : starterPending
                ? "Opening that conversation…"
                : "Your onboarding coach is thinking…",
          },
        ]
      : []),
  ];
}

export function getSuggestedReplies(state: OnboardingState | undefined): string[] {
  const mode = state?.conversation_mode;
  if (mode === "test_skills" && (state?.suggested_skills?.length ?? 0) > 0) {
    return (state?.suggested_skills ?? []).slice(0, 4).map((s) => `Let's practise ${s}`);
  }
  if (mode === "explore_projects" && (state?.suggested_projects?.length ?? 0) > 0) {
    return (state?.suggested_projects ?? [])
      .slice(0, 3)
      .map((p) => `Tell me more about ${p}`);
  }
  if (mode === "ai_interview") {
    return ["I'm ready — ask me about my background", "Start with my strongest project"];
  }
  if (mode === "career_goal") {
    const roles = (state?.suggested_roles ?? []).slice(0, 2);
    if (roles.length) {
      return [
        ...roles.map((r) => `I'm targeting ${r}`),
        "Help me prepare for technical rounds",
      ];
    }
    const skills = (state?.suggested_skills ?? []).slice(0, 2);
    if (skills.length) {
      return [
        `I want to practice ${skills.join(" and ")}`,
        "Help me prepare for technical rounds",
      ];
    }
    return ["I want a software engineering internship", "Help me prepare for technical rounds"];
  }
  return [];
}

export function profileCompleteness(
  items: { category: string; source?: string }[],
  hasResumeWelcome: boolean,
) {
  const hasSkills = items.some((i) => i.category === "skill");
  const hasProjects = items.some((i) => i.category === "project");
  const hasEducation = items.some((i) => i.category === "education");
  const hasResume =
    hasResumeWelcome || items.some((i) => (i.source || "").includes("resume"));
  const score =
    (hasSkills ? 25 : 0) +
    (hasProjects ? 25 : 0) +
    (hasEducation ? 25 : 0) +
    (hasResume ? 25 : 0);
  let nextHint = "Your profile looks complete — keep refining anytime.";
  if (!hasProjects) nextHint = "Add a project to reach 100%";
  else if (!hasSkills) nextHint = "Add a skill to reach 100%";
  else if (!hasEducation) nextHint = "Add education to reach 100%";
  else if (!hasResume) nextHint = "Upload a resume to reach 100%";
  return { percent: score, nextHint };
}
