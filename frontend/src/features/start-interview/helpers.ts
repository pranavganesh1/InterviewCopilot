import { ApiError, type OpenSession } from "../../lib/api";

export const PRESETS = [30, 45, 60, 90, 120, 180];

export type Mode = "strict" | "guided";
export type Phase =
  | "loading"
  | "resume"
  | "confirm-finish"
  | "confirm-new"
  | "confirm-close-empty"
  | "setup";

export type StartTrack = {
  id: string;
  subject: string;
  brief_status?: "authoring" | "ready" | "failed";
};

export type OpenSessionPayload = {
  session: OpenSession | null;
  sessions?: OpenSession[];
};

export function sessionSummary(row: OpenSession): string {
  const q = `Q${row.question_index}/${row.max_turns}`;
  const answered = `${row.answered_count} answered`;
  const mode = row.mode === "guided" ? "guided" : "strict";
  return `${q} · ${answered} · ${mode}`;
}

export function friendly(err: unknown): string {
  if (err instanceof ApiError) {
    const cause = (err.causeCode || "").toLowerCase();
    const wait =
      typeof err.retryAfterSeconds === "number" && err.retryAfterSeconds > 0
        ? Math.min(90, Math.ceil(err.retryAfterSeconds))
        : undefined;
    if (cause === "rate_limited") {
      return wait
        ? `Temporary request limit reached. Retry in about ${wait}s.`
        : "Temporary request limit reached. Wait a moment and try again.";
    }
    if (cause === "overloaded") {
      return "Temporary service overload. Wait a moment and try again.";
    }
    if (cause === "schema_rejected") {
      return "Interview preparation got an invalid AI response. Keep your settings and try again.";
    }
    if (cause === "timeout") {
      return "Starting the interview took too long. Keep your settings and try again.";
    }
    if (cause === "auth_failed") {
      return "AI provider authentication failed. Check server configuration.";
    }
    if (cause === "network") {
      return "Could not reach the AI provider. Check your connection and retry.";
    }
    if (err.status === 503) {
      if (/rate|quota|busy|overload/i.test(err.message || "")) {
        return "The interview model is busy right now. Wait a moment and try again.";
      }
      return (
        err.message ||
        "Could not start the interview. Keep your settings and try again."
      );
    }
    if (err.message) return err.message;
  }
  if (err instanceof Error && err.message?.includes("Brief yet")) {
    return "Your interview brief is still being generated. Please wait a moment and click Try again.";
  }
  if (err instanceof Error && err.message) return err.message;
  return "Something went wrong. Please try again.";
}

export function startedLabel(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const then = new Date(iso).getTime();
  if (Number.isNaN(then)) return null;
  const minutes = Math.max(0, Math.round((Date.now() - then) / 60000));
  if (minutes < 1) return "Started just now";
  if (minutes < 60) {
    return `Started ${minutes} minute${minutes === 1 ? "" : "s"} ago`;
  }
  const hours = Math.round(minutes / 60);
  if (hours < 24) return `Started ${hours} hour${hours === 1 ? "" : "s"} ago`;
  const days = Math.round(hours / 24);
  return `Started ${days} day${days === 1 ? "" : "s"} ago`;
}

export function remainingLabel(
  iso: string | null | undefined,
  duration: number | null | undefined,
): string | null {
  if (!iso || duration == null) return null;
  const elapsed = (Date.now() - new Date(iso).getTime()) / 60000;
  if (Number.isNaN(elapsed)) return null;
  const left = Math.max(0, Math.round(duration - elapsed));
  if (left < 60) return `${left} min left`;
  const hours = Math.floor(left / 60);
  const mins = left % 60;
  return mins ? `${hours} hr ${mins} min left` : `${hours} hr left`;
}

export function durationLabel(minutes: number): string {
  if (minutes < 60) return `${minutes} min`;
  const hours = minutes / 60;
  return `${hours} hr${hours > 1 ? "s" : ""}`;
}

export function focusable(root: HTMLElement): HTMLElement[] {
  return Array.from(
    root.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])',
    ),
  ).filter((el) => !el.hasAttribute("disabled"));
}
