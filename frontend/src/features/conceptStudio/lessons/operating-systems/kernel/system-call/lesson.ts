import { syscall } from "../../../../simulations/cycle";
import { CPU, OPEN, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const syscallLesson: CutawaySpec = {
  id: "os-syscall",
  choices: [
    {
      id: "call",
      label: "What the program asks",
      options: [
        { id: "read", label: "read" },
        { id: "write", label: "write" },
      ],
      defaultId: "read",
    },
  ],
  steps: [
    {
      id: "user",
      title: "The program cannot do it itself",
      caption: "Opening a file or moving bytes to a device is the kernel's job.",
      body: "The program runs on the user side of a gate. It asks. It does not reach into the disk on its own.",
      camera: WIDE,
    },
    {
      id: "gate",
      title: "Cross the gate",
      caption: "The system call switches to the kernel with a call number and its arguments.",
      body: "Read and write are different calls. The gate is the same. The kernel checks the request before it acts.",
      camera: OPEN,
    },
    {
      id: "kernel",
      title: "The kernel acts",
      caption: "The kernel performs the operation and prepares a result.",
      body: "A read loads 4 bytes. A write stores 4 bytes. The device is touched by the kernel, not by the user instruction.",
      camera: CPU,
    },
    {
      id: "return",
      title: "Return across the gate",
      caption: "Control and the result come back to the program.",
      body: "The program continues after the call. The kernel does not keep the CPU.",
      camera: CPU,
    },
  ],
  checkpoint: {
    prompt: "A read crosses the gate and the kernel loads 4 bytes. Where does that result go?",
    options: ["Back to the program", "It stays in the kernel", "Into the MMU"],
    answer: 0,
    explain: "The kernel does the work, then returns the result across the same gate. The program continues with those bytes.",
  },
  present(choice) {
    const result = syscall(choice.call ?? "read");
    return {
      screen: { headline: result.call, value: "gate", foot: "kernel" },
      readouts: [
        { label: "Call", value: result.call },
        { label: "Result", value: result.result },
      ],
      note:
        result.call === "write"
          ? "Write crosses the gate, the kernel stores 4 bytes, and the count returns to the program."
          : "Read crosses the gate, the kernel loads 4 bytes, and those bytes return to the program.",
      overlay: {
        focus: "syscall",
        headline: result.call,
        detail: result.result,
        rows: [
          { label: "Call", value: result.call, hot: true },
          { label: "Result", value: result.result },
        ],
      },
    };
  },
};
