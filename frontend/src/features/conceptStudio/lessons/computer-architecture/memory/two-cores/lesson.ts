import { twoCores } from "../../../../simulations/cores";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const twoCoresLesson: CutawaySpec = {
  id: "arch-cores",
  choices: [
    {
      id: "writer",
      label: "Which core writes the line",
      options: [
        { id: "A", label: "Core A writes 9" },
        { id: "B", label: "Core B writes 9" },
      ],
      defaultId: "A",
    },
  ],
  steps: [
    {
      id: "share",
      title: "One line, two copies",
      caption: "Both cores cached the same memory line. Each copy says 1.",
      body: "The line in memory is also 1. A later write changes one copy first.",
      camera: WIDE,
    },
    {
      id: "write",
      title: "One core writes",
      caption: "The writer updates its own copy to 9. The other core still shows 1.",
      body: "Until the cores coordinate, the quiet core would answer with the old value.",
      camera: OPEN,
    },
    {
      id: "stale",
      title: "The other copy is stale",
      caption: "Memory has not been told, and the other cache has not been updated.",
      body: "Two cores can disagree about one line. That disagreement is the stale copy.",
      camera: CPU,
    },
    {
      id: "sync",
      title: "They coordinate",
      caption: "After coordination, both caches and memory show 9.",
      body: "The quiet core no longer answers with 1. This lesson uses the computer's two cores, not a second machine.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "Core A writes 9. Core B still shows 1. What is true before they coordinate?",
    options: ["B's copy is stale", "Both copies already say 9", "The write failed"],
    answer: 0,
    explain: "A's cache has the new value. B's cache still has the old one until the cores coordinate and both copies become 9.",
  },
  present(choice, step) {
    const result = twoCores(choice.writer ?? "A", step >= 3);
    return {
      screen: {
        headline: result.stale ? "stale" : "match",
        value: `A${result.A} B${result.B}`,
        foot: `mem ${result.memory}`,
      },
      readouts: [
        { label: "A", value: String(result.A) },
        { label: "B", value: String(result.B) },
        { label: "Memory", value: String(result.memory) },
      ],
      note: result.stale
        ? `Core ${result.writer} wrote 9. The other core still shows 1, so its copy is stale.`
        : "The cores coordinated. Both caches and memory now hold 9.",
      overlay: {
        focus: "cores",
        headline: result.stale ? "Stale copy" : "Coordinated",
        detail: result.stale ? `Core ${result.writer} has 9` : "Both cores show 9",
        rows: [
          { label: "A", value: String(result.A), hot: result.writer === "A" },
          { label: "B", value: String(result.B), hot: result.writer === "B" },
          { label: "Stale", value: result.stale ? "yes" : "no" },
        ],
      },
    };
  },
};
