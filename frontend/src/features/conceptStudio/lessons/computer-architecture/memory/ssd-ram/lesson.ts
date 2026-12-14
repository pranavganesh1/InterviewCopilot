import { ssdVersusRam } from "../../../../simulations/blocks";
import { OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const ssdLesson: CutawaySpec = {
  id: "arch-ssd",
  choices: [
    {
      id: "place",
      label: "Where the page is",
      options: [
        { id: "ram", label: "In RAM" },
        { id: "ssd", label: "Only on the SSD" },
      ],
      defaultId: "ssd",
    },
  ],
  steps: [
    {
      id: "pair",
      title: "Working set and durable store",
      caption: "RAM is where the running program's pages live. The SSD keeps them when RAM does not.",
      body: "A hit in RAM never rides out to the SSD. A missing page uses the fault path.",
      camera: WIDE,
    },
    {
      id: "ask",
      title: "Ask RAM first",
      caption: "The lookup stops when the page is resident.",
      body: "The illustrative RAM cost is 100. That is a scale, not a measurement of this machine.",
      camera: OPEN,
    },
    {
      id: "miss",
      title: "A miss rides to the SSD",
      caption: "The page is read from the SSD and copied into a RAM frame.",
      body: "The illustrative SSD cost is 100000, a thousand times the RAM cost on this scale. After the copy, the page is resident.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "The page is not in RAM. Where does the fault path read it?",
    options: ["The SSD", "The MMU", "A CPU register"],
    answer: 0,
    explain: "RAM is the working set. A missing page is read from the SSD, then copied into RAM. The MMU only holds the table's address.",
  },
  present(choice) {
    const result = ssdVersusRam(choice.place !== "ssd");
    return {
      screen: {
        headline: result.ssd ? "miss" : "hit",
        value: result.where,
        foot: `cost ${result.cost}`,
      },
      readouts: [
        { label: "Where", value: result.where },
        { label: "Cost", value: String(result.cost) },
      ],
      note: result.ssd
        ? "The page is absent from RAM, so the fault path reads it from the SSD. The illustrative cost is 100000, then the page is copied into RAM."
        : "The page is already in RAM. The lookup stops there. The illustrative cost is 100, and the SSD stays idle.",
      overlay: {
        focus: "ssd",
        headline: result.ssd ? "SSD" : "RAM",
        detail: result.ssd ? "Read the SSD, then fill RAM" : "Stop in RAM",
        rows: [
          { label: "Where", value: result.where, hot: true },
          { label: "Cost", value: String(result.cost) },
        ],
        litFrame: result.ssd ? null : 7,
        fault: result.ssd,
      },
    };
  },
};
