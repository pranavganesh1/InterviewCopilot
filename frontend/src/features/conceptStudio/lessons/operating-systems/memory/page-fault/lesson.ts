import { pageFault } from "../../../../simulations/address";
import { BOARD, OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const pageFaultLesson: CutawaySpec = {
  id: "os-page-fault",
  choices: [
    {
      id: "page",
      label: "Page the program asks for",
      options: [
        { id: "3", label: "Page 3, already in RAM" },
        { id: "5", label: "Page 5, only on disk" },
      ],
      defaultId: "5",
    },
  ],
  steps: [
    {
      id: "ask",
      title: "The program names a page",
      caption: "The CPU asks the page table before it can use a physical frame.",
      body: "A page fault is a miss in that table. The instruction waits. It does not invent a physical address.",
      camera: WIDE,
    },
    {
      id: "open",
      title: "Open the case",
      caption: "The table is in RAM, and the disk is the place a missing page comes from.",
      body: "Frames 0 and 1 hold the page table. Page 3 is already valid in frame 7. Page 5 has no row.",
      camera: OPEN,
    },
    {
      id: "probe",
      title: "Probe the table",
      caption: "The MMU looks up the page. A resident page names its frame immediately.",
      body: "Page 3 hits frame 7. Page 5 is absent, so the MMU raises a fault and the CPU waits.",
      camera: BOARD,
    },
    {
      id: "disk",
      title: "Read the disk",
      caption: "The missing page is copied from its disk block.",
      body: "The fault handler reads the block that belongs to that page. The CPU is not stepping through the bytes itself.",
      camera: RAM,
    },
    {
      id: "frame",
      title: "Fill a free frame",
      caption: "The page becomes valid in a free frame, then the instruction retries.",
      body: "Frame 5 is free. After the copy, page 5 is valid there. A later lookup hits and does not go back to disk.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "Page 5 is missing. Frames 0 and 1 hold the table, and frame 5 is free. Where does the loaded page land?",
    options: ["Frame 7", "Frame 5", "Inside the MMU"],
    answer: 1,
    explain: "The table stays in frames 0 and 1. Frame 7 already holds page 3. The fault fills the free frame, frame 5.",
  },
  present(choice, step) {
    const result = pageFault(Number(choice.page ?? "5"));
    const landed = !result.fault || step >= 4;
    return {
      screen: {
        headline: result.fault ? "fault" : "hit",
        value: `page ${result.page}`,
        foot: landed ? `frame ${result.frame}` : "waiting",
      },
      readouts: [
        { label: "Page", value: String(result.page) },
        { label: "Frame", value: landed ? String(result.frame) : "fault" },
        { label: "Disk", value: result.fault ? `block ${result.diskBlock}` : "idle" },
      ],
      note: result.fault
        ? "Page 5 has no valid row. The handler loads disk block 5 into free frame 5, then the lookup hits."
        : "Page 3 is valid in frame 7. The CPU uses that frame and does not touch the disk.",
      overlay: {
        focus: result.fault && step === 3 ? "disk" : "ram",
        headline: result.fault ? "Page fault" : "Resident",
        detail: landed ? `Frame ${result.frame} holds the page` : "The table has no valid row",
        rows: [
          { label: "Page", value: String(result.page), hot: true },
          { label: "Frame", value: landed ? String(result.frame) : "—" },
        ],
        litFrame: landed ? result.frame : null,
        fault: result.fault && !landed,
      },
    };
  },
};
