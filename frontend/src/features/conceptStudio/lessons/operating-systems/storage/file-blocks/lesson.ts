import { readBlock } from "../../../../simulations/blocks";
import { OPEN, RAM, WIDE } from "../../../../engine/cameras";
import type { CutawaySpec } from "../../../../engine/cutaway";

export const fileBlocksLesson: CutawaySpec = {
  id: "os-file-blocks",
  choices: [
    {
      id: "index",
      label: "Which block of the file",
      options: [
        { id: "0", label: "First" },
        { id: "1", label: "Second" },
        { id: "2", label: "Third" },
      ],
      defaultId: "1",
    },
  ],
  steps: [
    {
      id: "name",
      title: "A file is a map",
      caption: "The name leads to an inode. The inode lists disk blocks. They do not have to sit in a row.",
      body: "This file's map is block 2, then block 5, then block 9. Reading the file follows the map, not the numeric neighbors on the platter.",
      camera: WIDE,
    },
    {
      id: "open",
      title: "Open the drive",
      caption: "The map is the small card. The platter holds the blocks it names.",
      body: "Block 3 can belong to some other file. Contiguous numbers are not the same thing as the next piece of this file.",
      camera: OPEN,
    },
    {
      id: "follow",
      title: "Follow one entry",
      caption: "The read asks for a position in the file. The map turns that position into a disk block.",
      body: "The second entry is disk block 5. A position past the map has no block.",
      camera: RAM,
    },
  ],
  checkpoint: {
    prompt: "The map is 2, then 5, then 9. Which disk block is the second block of the file?",
    options: ["Block 2", "Block 5", "Block 3"],
    answer: 1,
    explain: "The file order is the map order. The second entry is disk block 5, even though block 3 sits between 2 and 5 on the platter.",
  },
  present(choice) {
    const result = readBlock(Number(choice.index ?? "1"));
    return {
      screen: {
        headline: "read",
        value: result.block == null ? "miss" : `block ${result.block}`,
        foot: `index ${result.index}`,
      },
      readouts: [
        { label: "Index", value: String(result.index) },
        { label: "Block", value: result.block == null ? "fault" : String(result.block) },
      ],
      note: result.fault
        ? "That position is past the end of the map, so there is no disk block to read."
        : `File position ${result.index} is disk block ${result.block}. The map is 2, 5, 9.`,
      overlay: {
        focus: "blocks",
        headline: "File map 2 · 5 · 9",
        detail: result.block == null ? "No block for that index" : `Read disk block ${result.block}`,
        rows: [
          { label: "Index", value: String(result.index) },
          { label: "Block", value: result.block == null ? "fault" : String(result.block), hot: true },
        ],
        fault: result.fault,
      },
    };
  },
};
