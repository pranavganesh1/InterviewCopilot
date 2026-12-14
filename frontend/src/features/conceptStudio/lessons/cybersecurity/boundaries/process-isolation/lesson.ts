import { FLOOR } from "../../../../engine/cameras";
import type { CutawaySpec, FloorState } from "../../../../engine/cutaway";
import { isolation } from "../../../../simulations/trust";

export const isolationLesson: CutawaySpec = {
  id: "sec-isolation",
  choices: [
    {
      id: "action",
      label: "How A tries to share with B",
      options: [
        { id: "reach", label: "Read B's memory" },
        { id: "pipe", label: "Send on a pipe" },
      ],
      defaultId: "reach",
    },
  ],
  steps: [
    {
      id: "wall",
      title: "Two processes, one wall",
      caption: "Process isolation means A's reach into B's memory stops.",
      body: "The wall is the picture. The rule is that a process does not get to read another process's memory. This lesson does not show how to cross that wall.",
      camera: FLOOR,
    },
    {
      id: "reach",
      title: "A reach is refused",
      caption: "Choosing to read B's memory does not return B's bytes.",
      body: "The result is a blocked reach. B's room stays B's. Nothing in this step copies memory.",
      camera: FLOOR,
    },
    {
      id: "pipe",
      title: "A pipe is an explicit copy",
      caption: "If A sends on a pipe, B receives the message. B's memory is still not opened.",
      body: "The message in this example is hello. The pipe is a copy the operating system allows. It is not a hole into the other room.",
      camera: FLOOR,
    },
  ],
  checkpoint: {
    prompt: "Process A tries to read process B's memory. What happens?",
    options: ["The reach stops", "A reads B's bytes", "The queue copies the room"],
    answer: 0,
    explain: "Isolation refuses the read. A pipe can carry a message such as hello, and that still does not let A read B's memory.",
  },
  present(choice) {
    const state = isolation(choice.action ?? "reach");
    const floor: FloorState = {
      mode: "isolation",
      workers: [
        { id: "A", pose: "room" },
        { id: "B", pose: "room" },
      ],
      cpu: null,
      queue: [],
      holds: [],
      waiting: [],
      counter: null,
      shared: null,
      blocked: !state.allowed,
      pipe: state.delivered,
      gantt: [],
    };
    return {
      screen: { headline: state.path, value: state.delivered ?? "stopped", foot: "no memory read" },
      readouts: [
        { label: "Allowed", value: state.allowed ? "pipe" : "no" },
        { label: "Memory", value: "closed" },
      ],
      note: state.allowed
        ? "A pipe delivers hello. The delivery is a copy. A still cannot read B's memory."
        : "A's reach into B's memory stops. No bytes from B's room are returned.",
      overlay: { focus: "floor", headline: state.allowed ? "Pipe" : "Blocked", detail: state.delivered ?? "reach stops", rows: [] },
      floor,
    };
  },
};
