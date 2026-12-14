import { LEVELS, probe } from "../../../../simulations/hierarchy";
import { OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const hierarchyLesson: CutawaySpec = {
  id: "arch-hierarchy",
  choices: [
    {
      id: "holder",
      label: "Where the line actually sits",
      options: [
        { id: "register", label: "Register" },
        { id: "l1", label: "L1" },
        { id: "ram", label: "RAM" },
        { id: "ssd", label: "SSD" },
      ],
      defaultId: "ssd",
    },
  ],
  steps: [
    {
      id: "tower",
      title: "Four places, one load",
      caption: "A load checks a register, then L1, then RAM, then the SSD.",
      body: "It stops at the first level that has the line. Each further level costs more. The numbers are textbook orders of magnitude, not a stopwatch on this machine.",
      camera: WIDE,
    },
    {
      id: "fall",
      title: "The probe falls",
      caption: "Empty levels are visited and passed.",
      body: "If only the SSD has the line, the probe visits all four levels and pays the SSD cost.",
      camera: OPEN,
    },
    {
      id: "stop",
      title: "Stop where it hits",
      caption: "The answering level supplies the line. Lower levels are not asked.",
      body: "A register hit costs 1. An L1 hit costs 4. RAM costs 100. The SSD costs 100000 on this scale.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "The line is only on the SSD. What does this probe cost?",
    options: ["1, a register hit", "4, an L1 hit", "100000, after falling to the SSD"],
    answer: 2,
    explain: "The probe checks the register, L1, and RAM, misses, and pays the SSD's cost of 100000. It does not stop at a faster level that does not have the line.",
  },
  present(choice) {
    const result = probe(choice.holder ?? "ssd");
    const label = LEVELS.find((level) => level.id === result.holder)?.label ?? "RAM";
    return {
      screen: { headline: "probe", value: label, foot: `cost ${result.cost}` },
      readouts: [
        { label: "Stop", value: label },
        { label: "Cost", value: String(result.cost) },
        { label: "Visited", value: String(result.visited.length) },
      ],
      note: `The probe visits ${result.visited.join(", ")} and stops at ${label}. The illustrative cost is ${result.cost}.`,
      overlay: {
        focus: "hierarchy",
        headline: "Memory hierarchy",
        detail: `Stop at ${label}`,
        rows: [
          { label: "Stop", value: label, hot: true },
          { label: "Cost", value: String(result.cost) },
        ],
        litFrame: result.holder === "ram" || result.holder === "ssd" ? 4 : null,
      },
    };
  },
};
