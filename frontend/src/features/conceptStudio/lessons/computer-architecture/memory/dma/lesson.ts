import { dma } from "../../../../simulations/blocks";
import { OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const dmaLesson: CutawaySpec = {
  id: "arch-dma",
  choices: [
    {
      id: "bytes",
      label: "Transfer size",
      options: [
        { id: "64", label: "64 bytes" },
        { id: "128", label: "128 bytes" },
        { id: "256", label: "256 bytes" },
      ],
      defaultId: "128",
    },
  ],
  steps: [
    {
      id: "start",
      title: "The CPU starts the transfer",
      caption: "The core tells the device the address and the size, then leaves the bytes to the device.",
      body: "Programmed I/O would have the CPU copy every byte. DMA does not.",
      camera: WIDE,
    },
    {
      id: "path",
      title: "The device writes RAM",
      caption: "Bytes move from the device into memory on the DMA path.",
      body: "The ALU is not in that loop. The core can do other work until the device signals done.",
      camera: OPEN,
    },
    {
      id: "done",
      title: "Done",
      caption: "The device finishes and tells the CPU. That signal is the second CPU operation.",
      body: "A 128-byte transfer is two 64-byte chunks. The CPU still only starts it and hears that it finished.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "The device moves 128 bytes by DMA. What does the CPU do with those bytes?",
    options: ["Starts the transfer and hears done", "Copies each byte itself", "Stores them in the MMU"],
    answer: 0,
    explain: "DMA moves the bytes between the device and RAM. The CPU issues the start and receives done: two operations, not 128.",
  },
  present(choice) {
    const result = dma(Number(choice.bytes ?? "128"));
    return {
      screen: { headline: "DMA", value: `${result.bytes} B`, foot: `${result.chunks} chunks` },
      readouts: [
        { label: "Bytes", value: String(result.bytes) },
        { label: "CPU", value: String(result.cpuOps) },
        { label: "Chunks", value: String(result.chunks) },
      ],
      note: `The device moves ${result.bytes} bytes in ${result.chunks} chunks. The CPU's two operations are start and done, not ${result.programmedOps} byte copies.`,
      overlay: {
        focus: "dma",
        headline: "DMA",
        detail: `${result.bytes} bytes, CPU ops ${result.cpuOps}`,
        rows: [
          { label: "Bytes", value: String(result.bytes), hot: true },
          { label: "CPU", value: String(result.cpuOps) },
        ],
        litFrame: 6,
      },
    };
  },
};
