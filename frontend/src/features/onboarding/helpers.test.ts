import { describe, expect, it } from "vitest";
import { ApiError } from "../../lib/api";
import {
  buildMessages,
  coachErrorCopy,
  formatBytes,
  getSuggestedReplies,
  isNearBottom,
  messageKey,
  profileCompleteness,
} from "./helpers";

describe("onboarding pure helpers", () => {
  it("formats byte counts", () => {
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
  });

  it("detects near-bottom scrolling with a custom threshold", () => {
    const element = { scrollHeight: 1000, scrollTop: 895, clientHeight: 100 };
    expect(isNearBottom(element as HTMLElement, 10)).toBe(true);
    expect(isNearBottom(element as HTMLElement, 4)).toBe(false);
  });

  it("builds stable message keys", () => {
    expect(messageKey("user", "abcdefghij...", 3)).toBe("user:3:abcdefghij...");
    expect(messageKey("assistant", "hi", 0)).toBe("assistant:0:hi");
  });

  it("maps structured errors to retryable copy", () => {
    const busy = coachErrorCopy(
      new ApiError(503, "server said rate limit", {
        code: "rate_limited",
        causeCode: "rate_limited",
        retryAfterSeconds: 12.4,
      }),
    );
    expect(busy.kind).toBe("busy");
    expect(busy.retryAfter).toBe(13);
    expect(coachErrorCopy(new Error("Request timed out")).kind).toBe("network");
    expect(coachErrorCopy(new Error("boom")).kind).toBe("ours");
  });

  it("computes profile completeness and the next hint", () => {
    const empty = profileCompleteness([], false);
    expect(empty.percent).toBe(0);
    expect(empty.nextHint).toBe("Add a project to reach 100%");

    const full = profileCompleteness(
      [
        { category: "project" },
        { category: "skill" },
        { category: "education" },
        { category: "internship", source: "resume" },
      ],
      false,
    );
    expect(full.percent).toBe(100);
    expect(full.nextHint).toBe("Your profile looks complete — keep refining anytime.");
  });

  it("projects optimistic messages without duplicating server rows", () => {
    const messages = buildMessages({
      baseMessages: [{ role: "user", content: "hello" }],
      pendingUser: { content: "hello", status: "sending" },
      emptyFallback: null,
      chatPending: false,
      starterPending: false,
      saveGoalsPending: false,
      finished: false,
    });
    expect(messages).toHaveLength(1);

    const withPending = buildMessages({
      baseMessages: [],
      pendingUser: { content: "draft", status: "sending" },
      emptyFallback: "fallback",
      chatPending: true,
      starterPending: false,
      saveGoalsPending: false,
      finished: false,
    });
    expect(withPending.map((m) => m.role)).toEqual(["user", "pending"]);
  });

  it("derives suggested replies from the conversation mode", () => {
    expect(
      getSuggestedReplies({ conversation_mode: "ai_interview" } as never),
    ).toEqual([
      "I'm ready — ask me about my background",
      "Start with my strongest project",
    ]);
    expect(
      getSuggestedReplies({
        conversation_mode: "test_skills",
        suggested_skills: ["Python"],
      } as never),
    ).toEqual(["Let's practise Python"]);
    expect(getSuggestedReplies(undefined)).toEqual([]);
  });
});
