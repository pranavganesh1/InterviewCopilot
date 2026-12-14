/** Instruction cycle, ALU, pipeline, branch, interrupt, and the system-call gate. */

export const PROGRAM = [
  { pc: 0, text: "LOAD R1, 2", writes: "R1=2" },
  { pc: 1, text: "LOAD R2, 3", writes: "R2=3" },
  { pc: 2, text: "ADD R3, R1, R2", writes: "R3=5" },
  { pc: 3, text: "STORE R3", writes: "MEM=5" },
] as const;

export function instruction(index: number) {
  const pc = Math.max(0, Math.min(PROGRAM.length - 1, Math.floor(index)));
  return PROGRAM[pc];
}

export function alu(a: number, b: number): { a: number; b: number; result: number; dest: "R3" } {
  return { a, b, result: a + b, dest: "R3" };
}

const NAMES = ["A", "B", "C", "D"] as const;

/** Stage order is fetch, decode, execute, write-back. A stall on cycle 4 holds a bubble in execute. */
export function pipeline(cycle: number, stall: boolean): { stages: (string | null)[]; stall: boolean } {
  const cycleN = Math.min(4, Math.max(1, Math.round(cycle)));
  if (stall && cycleN === 4) return { stages: ["C", "B", null, "A"], stall: true };
  const stages: (string | null)[] = [null, null, null, null];
  for (let stage = 0; stage < 4; stage += 1) {
    const index = cycleN - 1 - stage;
    stages[stage] = index >= 0 && index < NAMES.length ? NAMES[index] : null;
  }
  return { stages, stall: false };
}

export function branch(wrong: boolean): { guess: "taken"; flushed: string[]; next: string } {
  if (wrong) return { guess: "taken", flushed: ["TAKEN"], next: "OTHER" };
  return { guess: "taken", flushed: [], next: "TAKEN" };
}

export function interrupt(fire: boolean): { saved: number | null; handler: boolean; pc: number } {
  if (fire) return { saved: 2, handler: true, pc: 2 };
  return { saved: null, handler: false, pc: 3 };
}

export function syscall(kind: string): { call: "read" | "write"; result: string } {
  if (kind === "write") return { call: "write", result: "4 bytes stored" };
  return { call: "read", result: "4 bytes loaded" };
}
