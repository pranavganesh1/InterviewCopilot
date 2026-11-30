import { describe, expect, it, vi } from "vitest";
import { ApiError, type OpenSession } from "../../lib/api";
import {
  durationLabel,
  friendly,
  remainingLabel,
  sessionSummary,
  startedLabel,
} from "./helpers";

const session = (overrides: Partial<OpenSession> = {}) =>
  ({
    id: "s1",
    mode: "guided",
    question_index: 2,
    max_turns: 10,
    answered_count: 2,
    status: "open",
    ...overrides,
  }) as OpenSession;

describe("start-interview pure helpers", () => {
  it("summarises an open session", () => {
    expect(sessionSummary(session())).toBe("Q2/10 · 2 answered · guided");
    expect(sessionSummary(session({ mode: "strict" }))).toBe("Q2/10 · 2 answered · strict");
  });

  it("formats durations", () => {
    expect(durationLabel(30)).toBe("30 min");
    expect(durationLabel(60)).toBe("1 hr");
    expect(durationLabel(180)).toBe("3 hrs");
  });

  it("maps API errors to actionable copy", () => {
    expect(
      friendly(
        new ApiError(429, "slow down", {
          causeCode: "rate_limited",
          retryAfterSeconds: 9.2,
        }),
      ),
    ).toBe("Temporary request limit reached. Retry in about 10s.");
    expect(friendly(new ApiError(503, "overloaded", { causeCode: "overloaded" }))).toBe(
      "Temporary service overload. Wait a moment and try again.",
    );
    expect(friendly(new Error("nope"))).toBe("nope");
    expect(friendly("unknown")).toBe("Something went wrong. Please try again.");
  });

  it("formats started labels relative to now", () => {
    vi.useFakeTimers();
    const now = new Date("2026-01-01T12:00:00Z").getTime();
    vi.setSystemTime(now);
    expect(startedLabel(new Date(now - 20_000).toISOString())).toBe("Started just now");
    expect(startedLabel(new Date(now - 3 * 60_000).toISOString())).toBe(
      "Started 3 minutes ago",
    );
    expect(startedLabel(new Date(now - 2 * 60 * 60_000).toISOString())).toBe(
      "Started 2 hours ago",
    );
    expect(startedLabel(undefined)).toBeNull();
    vi.useRealTimers();
  });

  it("formats remaining time", () => {
    vi.useFakeTimers();
    const now = new Date("2026-01-01T12:00:00Z").getTime();
    vi.setSystemTime(now);
    expect(remainingLabel(new Date(now - 10 * 60_000).toISOString(), 60)).toBe("50 min left");
    expect(remainingLabel(new Date(now - 30 * 60_000).toISOString(), 60)).toBe("30 min left");
    expect(remainingLabel(undefined, 60)).toBeNull();
    vi.useRealTimers();
  });
});
