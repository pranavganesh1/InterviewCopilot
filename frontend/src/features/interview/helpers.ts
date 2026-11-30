import type { SessionInfo, Turn, TurnResult } from "../../lib/api";

export const DEFAULT_MAX_TURNS = 15;

export type SessionPayload = { session: SessionInfo; turns: Turn[] };

export function mergeSubmitIntoCache(
  old: SessionPayload | undefined,
  vars: { answer: string; turnIndex: number },
  d: TurnResult,
): SessionPayload | undefined {
  if (!old) return old;
  const turns = old.turns.map((t) =>
    t.turn_index === vars.turnIndex
      ? { ...t, answer: vars.answer, evaluation: d.evaluation }
      : t,
  );
  if (d.turn && !turns.some((t) => t.turn_index === d.turn!.turn_index)) {
    turns.push({ ...d.turn, answer: d.turn.answer ?? null });
  }
  return {
    session: {
      ...old.session,
      status: d.completed ? "completed" : old.session.status,
    },
    turns,
  };
}

export function isUnansweredTurn(t: Turn | null | undefined): boolean {
  return !!t && (t.answer === null || t.answer === undefined || t.answer === "");
}
