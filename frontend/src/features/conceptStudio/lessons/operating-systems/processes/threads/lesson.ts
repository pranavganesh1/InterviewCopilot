import { FLOOR } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { threadShare } from "../../../../simulations/schedule";

export const threadsLesson: CutawaySpec = {
  id: "os-threads",
  choices: [
    {
      id: "flag",
      label: "Shared flag",
      options: [
        { id: "clear", label: "Clear" },
        { id: "set", label: "Set" },
      ],
      defaultId: "clear",
    },
  ],
  steps: [
    {
      id: "room",
      title: "One process, two threads",
      caption: "The threads share the process memory. Each keeps a private stack.",
      body: "A thread is not a second process. T1 and T2 stand in the same room. The two dark columns are their stacks. The shelf is the shared flag. The workers are the picture. The sharing rule is the operating system's.",
      camera: FLOOR,
    },
    {
      id: "flag",
      title: "Both read the shelf",
      caption: "Set or clear the flag. Both threads see that same value.",
      body: "Neither thread has a private copy of the flag. That is why a later lesson needs a lock before they both update a shared counter.",
      camera: FLOOR,
    },
    {
      id: "stacks",
      title: "The stacks stay private",
      caption: "Each thread can push its own stack without pushing the other's.",
      body: "Sharing the heap does not share the stack. A call in T1 does not appear on T2's stack.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "Two threads share a flag, and the flag is set. What do they see?",
    options: ["The same flag", "Two private copies of the flag", "Each other's stack"],
    answer: 0,
    explain: "The flag lives in the shared process memory, so both threads read set. Their stacks stay private.",
  },
  present(choice) {
    const state = threadShare(choice.flag === "set");
    const floor: FloorState = {
      mode: "threads",
      workers: [
        { id: "T1", pose: "cpu" },
        { id: "T2", pose: "room" },
      ],
      cpu: "T1",
      queue: ["T2"],
      holds: [],
      waiting: [],
      counter: null,
      shared: state.shared,
      blocked: false,
      pipe: null,
      gantt: [],
    };
    return {
      screen: { headline: "threads", value: state.shared, foot: "one room" },
      readouts: [
        { label: "Shared", value: state.shared },
        { label: "Stacks", value: "T1 T2" },
      ],
      note: `The shared flag is ${state.shared}. T1 and T2 both see it. Each still has its own stack.`,
      overlay: { focus: "floor", headline: "Threads", detail: state.shared, rows: [] },
      floor,
    };
  },
};
