import { describe, expect, it } from "vitest";
import type { SessionInfo, Turn, TurnResult } from "../../lib/api";
import { isUnansweredTurn, mergeSubmitIntoCache } from "./helpers";

const session = { id: "s1", status: "active" } as SessionInfo;
const turn = (index: number, answer: string | null) =>
  ({ turn_index: index, answer, question: `Q${index}` }) as Turn;

describe("interview pure helpers", () => {
  it("recognises unanswered turns", () => {
    expect(isUnansweredTurn(turn(1, null))).toBe(true);
    expect(isUnansweredTurn(turn(1, ""))).toBe(true);
    expect(isUnansweredTurn(turn(1, "answer"))).toBe(false);
    expect(isUnansweredTurn(null)).toBe(false);
  });

  it("merges a submitted answer into the cached session", () => {
    const old = { session, turns: [turn(1, null), turn(2, null)] };
    const result = mergeSubmitIntoCache(
      old,
      { answer: "my answer", turnIndex: 1 },
      {
        completed: false,
        evaluation: { coverage: "good", strengths: [], gaps: [] },
      } as TurnResult,
    );
    expect(result?.turns[0].answer).toBe("my answer");
    expect(result?.turns[0].evaluation?.coverage).toBe("good");
    expect(result?.turns[1].answer).toBeNull();
    expect(result?.session.status).toBe("active");
  });

  it("marks the session completed and appends the next turn", () => {
    const next = turn(2, null);
    const result = mergeSubmitIntoCache(
      { session, turns: [turn(1, null)] },
      { answer: "done", turnIndex: 1 },
      {
        completed: true,
        turn: next,
        evaluation: { coverage: "excellent", strengths: [], gaps: [] },
      } as TurnResult,
    );
    expect(result?.session.status).toBe("completed");
    expect(result?.turns).toHaveLength(2);
    expect(result?.turns[1].answer).toBeNull();
  });

  it("returns the original value when there is no cache", () => {
    expect(mergeSubmitIntoCache(undefined, { answer: "a", turnIndex: 1 }, {} as TurnResult)).toBeUndefined();
  });
});
