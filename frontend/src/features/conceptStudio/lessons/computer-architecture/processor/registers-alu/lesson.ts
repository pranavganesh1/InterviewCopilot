import { alu } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const aluLesson: CutawaySpec = {
  id: "arch-alu",
  choices: [
    {
      id: "a",
      label: "R1",
      options: [
        { id: "2", label: "2" },
        { id: "4", label: "4" },
        { id: "7", label: "7" },
      ],
      defaultId: "2",
    },
    {
      id: "b",
      label: "R2",
      options: [
        { id: "3", label: "3" },
        { id: "1", label: "1" },
        { id: "5", label: "5" },
      ],
      defaultId: "3",
    },
  ],
  steps: [
    {
      id: "file",
      title: "Values live in registers",
      caption: "The ALU does not read RAM for these operands. It reads the register file.",
      body: "R1 and R2 hold the numbers about to be added. R3 is the destination.",
      camera: WIDE,
    },
    {
      id: "read",
      title: "Read two registers",
      caption: "Both operands arrive at the ALU in the same step.",
      body: "Changing R1 or R2 changes the add. The rest of the machine waits for the result.",
      camera: OPEN,
    },
    {
      id: "add",
      title: "The ALU adds",
      caption: "The sum is written back to R3.",
      body: "The default 2 + 3 writes 5. This is the execute step of ADD, shown on its own.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "R1 is 2 and R2 is 3. ADD writes R3. What does R3 hold afterward?",
    options: ["5", "2", "23"],
    answer: 0,
    explain: "The ALU adds the two register values and writes the sum to R3. 2 + 3 is 5.",
  },
  present(choice) {
    const result = alu(Number(choice.a ?? "2"), Number(choice.b ?? "3"));
    return {
      screen: { headline: "ADD", value: String(result.result), foot: "R3" },
      readouts: [
        { label: "R1", value: String(result.a) },
        { label: "R2", value: String(result.b) },
        { label: "R3", value: String(result.result) },
      ],
      note: `The ALU adds R1 (${result.a}) and R2 (${result.b}) and writes ${result.result} to R3.`,
      overlay: {
        focus: "alu",
        headline: "ADD",
        detail: `R3 = ${result.result}`,
        rows: [
          { label: "A", value: String(result.a), hot: true },
          { label: "B", value: String(result.b), hot: true },
          { label: "R3", value: String(result.result) },
        ],
      },
    };
  },
};
