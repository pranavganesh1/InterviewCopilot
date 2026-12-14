import { interrupt } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const interruptLesson: CutawaySpec = {
  id: "arch-interrupt",
  choices: [
    {
      id: "bell",
      label: "Device bell",
      options: [
        { id: "quiet", label: "No interrupt" },
        { id: "fire", label: "Bell at PC 2" },
      ],
      defaultId: "fire",
    },
  ],
  steps: [
    {
      id: "run",
      title: "The core is mid-program",
      caption: "The program counter is 2. A device can ring a bell without being the next instruction.",
      body: "Until the bell rings, the core finishes the instruction and moves to PC 3.",
      camera: WIDE,
    },
    {
      id: "save",
      title: "Save the place",
      caption: "The bell saves PC 2 before the handler runs.",
      body: "The saved value is how the core knows where to come back. The handler does not guess.",
      camera: OPEN,
    },
    {
      id: "handle",
      title: "Run the handler",
      caption: "The core runs the device handler, then restores the saved PC.",
      body: "With no bell, nothing is saved and the PC simply advances to 3.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "The bell rings while the program counter is 2. What does the core save?",
    options: ["PC 2", "The handler's result", "Nothing"],
    answer: 0,
    explain: "The interrupt saves the place it was, PC 2, runs the handler, and restores that same PC.",
  },
  present(choice) {
    const result = interrupt(choice.bell === "fire");
    return {
      screen: {
        headline: result.handler ? "bell" : "run",
        value: result.saved == null ? `PC ${result.pc}` : `save ${result.saved}`,
        foot: result.handler ? "handler" : "next",
      },
      readouts: [
        { label: "Saved", value: result.saved == null ? "none" : String(result.saved) },
        { label: "PC", value: String(result.pc) },
      ],
      note: result.handler
        ? "The bell saves PC 2, the handler runs, and the core returns to that saved PC."
        : "No bell rings. The core does not save a PC, and the next instruction is at PC 3.",
      overlay: {
        focus: "interrupt",
        headline: result.handler ? "Interrupt" : "No bell",
        detail: result.handler ? "Saved PC 2" : "PC advances to 3",
        rows: [
          { label: "Saved", value: result.saved == null ? "none" : String(result.saved), hot: true },
          { label: "PC", value: String(result.pc) },
        ],
      },
    };
  },
};
