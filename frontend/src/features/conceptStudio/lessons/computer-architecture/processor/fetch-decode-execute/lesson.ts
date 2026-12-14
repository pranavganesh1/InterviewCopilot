import { instruction } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const fetchLesson: CutawaySpec = {
  id: "arch-cycle",
  choices: [
    {
      id: "pc",
      label: "Instruction to step through",
      options: [
        { id: "0", label: "LOAD R1, 2" },
        { id: "1", label: "LOAD R2, 3" },
        { id: "2", label: "ADD R3, R1, R2" },
        { id: "3", label: "STORE R3" },
      ],
      defaultId: "2",
    },
  ],
  steps: [
    {
      id: "pc",
      title: "The program counter",
      caption: "The core's next job is the instruction at the program counter.",
      body: "This program loads 2 into R1, loads 3 into R2, adds them into R3, then stores R3.",
      camera: WIDE,
    },
    {
      id: "fetch",
      title: "Fetch",
      caption: "The instruction word travels from memory into the instruction register.",
      body: "Fetch does not add or store yet. It only brings the instruction in.",
      camera: OPEN,
    },
    {
      id: "decode",
      title: "Decode",
      caption: "The decoder reads the opcode and which registers it names.",
      body: "ADD names R1 and R2 as sources and R3 as the destination. The ALU has not run.",
      camera: CPU,
    },
    {
      id: "execute",
      title: "Execute",
      caption: "The core does what the decoded instruction said.",
      body: "ADD writes R3. LOAD writes a register. STORE writes memory. Then the program counter moves on.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "R1 holds 2 and R2 holds 3. The instruction is ADD R3, R1, R2. What does execute write?",
    options: ["R3 = 5", "R1 = 5", "Nothing, decode already added them"],
    answer: 0,
    explain: "Fetch brings the instruction in, decode names the registers, and execute performs the add. 2 + 3 is written to R3.",
  },
  present(choice, step) {
    const current = instruction(Number(choice.pc ?? "2"));
    const phase = step < 1 ? "fetch" : step === 1 ? "fetch" : step === 2 ? "decode" : "execute";
    const shown = phase === "execute" ? current.writes : current.text;
    return {
      screen: { headline: phase, value: current.text, foot: `PC ${current.pc}` },
      readouts: [
        { label: "PC", value: String(current.pc) },
        { label: "Phase", value: phase },
        { label: "Effect", value: phase === "execute" ? current.writes : "pending" },
      ],
      note:
        phase === "execute"
          ? `${current.text} executes and writes ${current.writes}.`
          : `${current.text} is in the ${phase} phase. The write ${current.writes} waits for execute.`,
      overlay: {
        focus: phase === "execute" ? "alu" : "pipeline",
        headline: phase,
        detail: shown,
        rows: [
          { label: "PC", value: String(current.pc), hot: true },
          { label: "A", value: phase === "execute" ? current.writes : current.text },
          { label: "B", value: "" },
          { label: "R3", value: phase === "execute" && current.writes.startsWith("R3") ? "5" : "—" },
        ],
      },
    };
  },
};
