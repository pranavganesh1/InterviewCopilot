import type { Camera } from "../../../../engine/clock";
import type { JourneyStep } from "../../../../engine/journey";

export const WIDE: Camera = { x: 0, y: 0, w: 1100, h: 640 };

export type JourneyScene =
  | "editor"
  | "compile"
  | "launch"
  | "space"
  | "cpu"
  | "mmu"
  | "pages"
  | "lookup"
  | "physical"
  | "fault"
  | "laboratory"
  | "check";

export type PagingStep = JourneyStep & {
  scene: JourneyScene;
  camera: Camera;
};

export const PAGING_STEPS: PagingStep[] = [
  {
    id: "editor",
    chapter: "A program someone can run",
    title: "Writing the program",
    scene: "editor",
    lead: "A developer writes a C program that stores 25 and prints it.",
    body: "The file main.c is source code: text for people and for the compiler. The processor does not execute C. It executes machine instructions. Nothing on this screen is a memory address yet.",
    look: "The editor shows the program. The line int x = 25 is the value this lesson will follow.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "compile",
    chapter: "A program someone can run",
    title: "Compiling with GCC",
    scene: "compile",
    lead: "GCC reads main.c and writes an executable of machine instructions.",
    body: "Compilation is a translation from source text into an executable file. The executable can sit on disk. Compiling it does not mean every byte of it is already in RAM.",
    look: "The source card becomes the executable card. The arrow is GCC, not the processor.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "launch",
    chapter: "The operating system starts a process",
    title: "Running the program",
    scene: "launch",
    lead: "Launching the executable asks the operating system to create a process.",
    body: "The process receives its own virtual address space. The operating system prepares the executable's code and data for that space. It does not have to copy the entire file into RAM before the first instruction runs.",
    look: "The process exists. Its pages are a plan, not a full copy of the file in the RAM modules.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "space",
    chapter: "The operating system starts a process",
    title: "The process has its own virtual memory",
    scene: "space",
    lead: "Code, data, heap, and stack are regions of this process's virtual addresses.",
    body: "Another process can use the same virtual numbers for different bytes. That is why a virtual address is not yet a location on the RAM modules. The variable x lives in this process's data, under a virtual name.",
    look: "Four regions, one process. No physical address is shown.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "cpu",
    chapter: "The processor asks for a byte",
    title: "The CPU reaches the variable",
    scene: "cpu",
    lead: "An instruction needs the bytes that hold x.",
    body: "In this lesson the instruction uses virtual address 0x0325. That number is an illustrative simulation value so the arithmetic stays visible. GCC is not guaranteed to put x at 0x0325.",
    look: "The address token is 0x0325. It has not been translated.",
    formula: "0x0325 = 805 in decimal. Teaching value, not a GCC guarantee.",
    camera: WIDE,
  },
  {
    id: "mmu",
    chapter: "The processor asks for a byte",
    title: "The MMU must translate the address",
    scene: "mmu",
    lead: "The memory management unit sits in the processor and rewrites the address before RAM is touched.",
    body: "If 0x0325 were sent straight to the modules, it would mean whatever happens to sit at that physical number. The MMU applies this process's map so the access stays inside the frames the operating system assigned.",
    look: "The MMU is highlighted inside the processor. The path into RAM waits on the translation.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "pages",
    chapter: "Pages and frames",
    title: "Equal blocks on both sides of the map",
    scene: "pages",
    lead: "Virtual memory is cut into pages. Physical memory is cut into frames of the same size.",
    body: "Same size means a page fits a frame, and the byte's position inside the block does not change. This lesson uses 256-byte pages so the numbers stay small. Modern systems commonly use 4 KiB pages.",
    look: "The page strip and the frame strip use one block size. The grid is a diagram. The RAM modules remain the hardware.",
    formula: "Page size in this example = 256 bytes = 2^8.",
    camera: WIDE,
  },
  {
    id: "lookup",
    chapter: "Pages and frames",
    title: "The page table maps page 3 to frame 7",
    scene: "lookup",
    lead: "The page table is a data structure in RAM. The MMU looks up the page number.",
    body: "The row for page 3 is valid and names frame 7. The operating system decides where the table itself lives. This picture shows the table in RAM. It does not claim that every machine pins that table to the same frames.",
    look: "Page 3's row lights up. Frame 7 is the mapped block. The offset is not looked up.",
    formula: "Page table[3] → frame 7, allowed, resident.",
    camera: WIDE,
  },
  {
    id: "physical",
    chapter: "The physical address",
    title: "Frame 7 plus offset 37 is 1829",
    scene: "physical",
    lead: "The physical address is the start of the frame plus the offset inside the page.",
    body: "Only a resident, allowed page produces this number. The offset is copied. The frame number replaces the page number.",
    look: "Each line of the arithmetic appears with the step, and frame 7 is marked on the diagram.",
    formula: "805 // 256 = 3. 805 % 256 = 37. (7 × 256) + 37 = 1829 = 0x0725.",
    camera: WIDE,
  },
  {
    id: "faults",
    chapter: "When the access cannot finish",
    title: "A missing page is not an illegal access",
    scene: "fault",
    lead: "A page fault means the processor stopped because the translation could not complete.",
    body: "If the page is allowed but not resident, the operating system may load it, update the table, and retry the instruction. If the access is not allowed, the operating system does not fetch a page. It reports the fault. A page fault is not always a disk read.",
    look: "Switch the two cases. The not-resident case can return to a successful translation. The forbidden case does not.",
    formula: null,
    camera: WIDE,
  },
  {
    id: "laboratory",
    chapter: "Try the same rules",
    title: "Change the address, the page, and the permissions",
    scene: "laboratory",
    lead: "The picture, the table, and the arithmetic follow the laboratory controls.",
    body: "You can change the virtual address, the page size, the frame for that page, whether the page is resident, and whether the access is allowed. 256, 1024, and 4096 are the page sizes in this experiment. 4096 is 4 KiB.",
    look: "Press Translate after a change. Reset returns to 0x0325, 256 bytes, frame 7, resident, allowed.",
    formula: "Page = virtual address // page size. Offset = virtual address % page size. Physical = frame × page size + offset, only when the page is allowed and resident.",
    camera: WIDE,
  },
  {
    id: "check",
    chapter: "The whole path",
    title: "From main.c to a physical byte",
    scene: "check",
    lead: "Source code was compiled, a process was created, and one illustrative address was translated.",
    body: "The processor never ran the C text. It ran machine instructions in a virtual address space. The MMU turned page 3 and offset 37 into frame 7 and physical address 1829. A fault stops that last step when the page is absent or the access is not allowed.",
    look: "The journey strip is the summary. The checkpoint asks for the physical address and for what a not-resident page means.",
    formula: "0x0325 → page 3, offset 37, frame 7, physical 0x0725.",
    camera: WIDE,
  },
];

export const PAGING_INPUTS = {
  defaultAddress: "0x0325",
  unmappedAddress: "0x0500",
  invalidAddress: "0x0410",
  offsetBits: 8,
  minOffsetBits: 4,
  maxOffsetBits: 12,
};

export const PAGING_CHECKPOINT = {
  prompt: "In the teaching example, virtual address 0x0325 uses 256-byte pages and page 3 is resident in frame 7. What is the physical address?",
  options: ["0x0325", "0x0725", "0x0307"],
  answer: 1,
  explain:
    "805 // 256 = 3 and 805 % 256 = 37. (7 × 256) + 37 = 1829 = 0x0725. 0x0325 is the virtual address. 0x0307 pastes the page and the frame together.",
};

export const PAGING_FAULT_CHECKPOINT = {
  prompt: "The page is allowed, but it is not currently in RAM. What should happen?",
  options: [
    "The processor uses a physical address anyway",
    "The processor faults, and the operating system may load the page and retry",
    "The operating system always reads the disk",
  ],
  answer: 1,
  explain:
    "A not-resident page raises a page fault. The operating system can bring the page in, update the table, and retry the instruction. Loading the page is not the same as always reading the disk, and a forbidden access is not handled this way.",
};
