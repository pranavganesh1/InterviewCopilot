import { cacheAccess } from "../../../../simulations/hierarchy";
import { OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const cacheLesson: CutawaySpec = {
  id: "arch-cache",
  choices: [
    {
      id: "address",
      label: "Address to load",
      options: [
        { id: "4096", label: "0x1000, in L1" },
        { id: "8192", label: "0x2000, not in L1" },
      ],
      defaultId: "4096",
    },
  ],
  steps: [
    {
      id: "ask",
      title: "Look nearby first",
      caption: "L1 is a small copy of lines the core has used. The lookup starts there.",
      body: "This L1 holds the line at 0x1000. A hit never travels out to the memory modules.",
      camera: WIDE,
    },
    {
      id: "shelf",
      title: "The L1 shelf",
      caption: "The asked address is compared with the line on the shelf.",
      body: "0x1000 matches. 0x2000 does not, so the load continues to RAM.",
      camera: OPEN,
    },
    {
      id: "fill",
      title: "Miss fills the line",
      caption: "RAM answers, and the line is copied onto the shelf for next time.",
      body: "The miss costs a RAM trip. The following load of that same line can hit.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "L1 holds the line at 0x1000. The load asks for 0x2000. What happens?",
    options: ["L1 hit", "Miss, then the line is filled from RAM", "Page fault"],
    answer: 1,
    explain: "0x2000 is not the line on the shelf. The load goes to RAM and fills L1 with that line.",
  },
  present(choice) {
    const address = Number(choice.address ?? "4096");
    const result = cacheAccess(address);
    const hex = `0x${result.address.toString(16)}`;
    return {
      screen: { headline: result.hit ? "hit" : "miss", value: hex, foot: result.hit ? "L1" : "RAM" },
      readouts: [
        { label: "Address", value: hex },
        { label: "L1", value: result.hit ? "hit" : "miss" },
        { label: "Cost", value: String(result.cost) },
      ],
      note: result.hit
        ? "0x1000 is already on the L1 shelf, so the load stops there. The illustrative cost is 4."
        : "0x2000 misses. RAM answers, the line is filled into L1, and the illustrative cost is 100.",
      overlay: {
        focus: "cache",
        headline: result.hit ? "Cache hit" : "Cache miss",
        detail: result.hit ? "Stop at L1" : "Fill L1 from RAM",
        rows: [
          { label: "Stop", value: result.hit ? "L1" : "RAM", hot: true },
          { label: "Cost", value: String(result.cost) },
        ],
        fault: false,
      },
    };
  },
};
