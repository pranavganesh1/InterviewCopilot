import { pipeline } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

const STAGE = ["IF", "ID", "EX", "WB"];

export const pipelineLesson: CutawaySpec = {
  id: "arch-pipeline",
  choices: [
    {
      id: "flow",
      label: "Execute stage",
      options: [
        { id: "flow", label: "Keep flowing" },
        { id: "stall", label: "Stall on cycle 4" },
      ],
      defaultId: "flow",
    },
  ],
  steps: [
    {
      id: "c1",
      title: "Cycle 1",
      caption: "Only fetch is busy. Instruction A enters.",
      body: "A pipeline holds a different instruction in each stage. Later cycles fill the rest.",
      camera: WIDE,
    },
    {
      id: "c2",
      title: "Cycle 2",
      caption: "A moves to decode. B is fetched.",
      body: "Each cycle, every occupied stage hands its instruction to the next stage.",
      camera: OPEN,
    },
    {
      id: "c3",
      title: "Cycle 3",
      caption: "A executes, B decodes, C is fetched.",
      body: "Three instructions are in flight. None of them is finished except by reaching write-back.",
      camera: CPU,
    },
    {
      id: "c4",
      title: "Cycle 4",
      caption: "Without a stall, D is fetched and A reaches write-back.",
      body: "A stall puts a bubble in execute. A still writes back, and the instructions behind the bubble wait.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "Four stages are busy and nothing stalls. On cycle 4, which instruction is in write-back?",
    options: ["A", "D", "A bubble"],
    answer: 0,
    explain: "A was fetched on cycle 1, so on cycle 4 it has walked fetch, decode, execute, and write-back.",
  },
  present(choice, step) {
    const stall = choice.flow === "stall";
    const result = pipeline(step + 1, stall);
    const labels = result.stages.map((name, index) => `${STAGE[index]} ${name ?? "bubble"}`);
    return {
      screen: { headline: result.stall ? "stall" : "flow", value: `cycle ${step + 1}`, foot: labels[3] },
      readouts: STAGE.map((name, index) => ({ label: name, value: result.stages[index] ?? "bubble" })),
      note: result.stall
        ? "Cycle 4 stalls in execute. A still reaches write-back. B and C wait, and the execute stage is a bubble."
        : `Cycle ${step + 1} advances every stage. ${labels.join(", ")}.`,
      overlay: {
        focus: "pipeline",
        headline: result.stall ? "Stall" : `Cycle ${step + 1}`,
        detail: labels.join("  "),
        rows: STAGE.map((name, index) => ({
          label: name,
          value: result.stages[index] ?? "·",
          hot: result.stages[index] == null,
        })),
      },
    };
  },
};
