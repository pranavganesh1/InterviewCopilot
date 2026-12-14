import { tlbLookup } from "../../../../simulations/address";
import { BOARD, CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const tlbLesson: CutawaySpec = {
  id: "os-tlb",
  choices: [
    {
      id: "lookup",
      label: "What the MMU consults",
      options: [
        { id: "3", label: "Page 3, TLB warm" },
        { id: "1", label: "Page 1, not in the TLB" },
        { id: "flush", label: "Flush, then page 3" },
      ],
      defaultId: "3",
    },
  ],
  steps: [
    {
      id: "shelf",
      title: "A small shelf on the CPU",
      caption: "The TLB remembers a few page-to-frame rows so a hit never walks RAM.",
      body: "The page table is still in memory. The TLB is a cache of some of its rows, inside the processor.",
      camera: WIDE,
    },
    {
      id: "open",
      title: "Open the processor",
      caption: "The shelf sits beside the MMU. The full table stays in RAM.",
      body: "This machine's TLB currently holds one row: page 3 maps to frame 7.",
      camera: OPEN,
    },
    {
      id: "hit",
      title: "Hit or walk",
      caption: "A warm page answers from the shelf. Anything else walks the table and refills the shelf.",
      body: "Flushing the shelf forces the next lookup to walk, even for page 3. An invalid row still faults after the walk.",
      camera: CPU,
    },
    {
      id: "refill",
      title: "Refill after a miss",
      caption: "The walked row is written back onto the shelf for the next time.",
      body: "Page 1 is valid in frame 4, so a miss refills the TLB with that row. The bytes themselves do not move.",
      camera: BOARD,
    },
  ],
  checkpoint: {
    prompt: "The TLB holds page 3 → frame 7, and it has not been flushed. The program asks for page 3. What happens?",
    options: ["TLB hit, no table walk", "Always read the table in RAM", "Page fault"],
    answer: 0,
    explain: "Page 3 is on the shelf, so the MMU takes frame 7 without walking the table. A flush would make the same page walk.",
  },
  present(choice) {
    const flushed = choice.lookup === "flush";
    const page = choice.lookup === "1" ? 1 : 3;
    const result = tlbLookup(page, flushed);
    return {
      screen: {
        headline: result.hit ? "TLB hit" : "TLB miss",
        value: `page ${result.page}`,
        foot: result.frame == null ? "fault" : `frame ${result.frame}`,
      },
      readouts: [
        { label: "TLB", value: result.hit ? "hit" : "miss" },
        { label: "Walk", value: result.walked ? "yes" : "no" },
        { label: "Frame", value: result.frame == null ? "fault" : String(result.frame) },
      ],
      note: result.hit
        ? "Page 3 is already on the shelf, so the MMU does not walk the table in RAM."
        : result.fault
          ? "The walk found an invalid row. The TLB cannot invent a frame."
          : "The shelf missed. The walk found the row in RAM and refills the TLB with it.",
      overlay: {
        focus: "tlb",
        headline: result.hit ? "TLB hit" : "Table walk",
        detail: result.hit ? "Frame 7 comes from the shelf" : "The shelf is refilled from RAM",
        rows: [
          { label: "TLB", value: result.hit ? "hit" : "miss", hot: true },
          { label: "Frame", value: result.frame == null ? "fault" : String(result.frame) },
        ],
        litFrame: result.frame,
        fault: result.fault,
      },
    };
  },
};
