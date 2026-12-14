import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const dsaLessons: StudioSpec[] = [
  lesson(
    "dsa-array",
    "Index into contiguous memory in O(1).",
    "structure",
    [
      ["real", "Real world", "Where array shows up", "A concrete product moment that needs array.", "Teams hit this when users or jobs depend on correct array behavior under load and failure.", "The scene cast for array."],
      ["why", "Why", "Why array exists", "Index into contiguous memory in O(1).", "Without a clear approach, systems guess, block, or lose data. Array names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How array works", "Follow the internal steps that implement array.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When array goes wrong", "Stress the access pattern control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of array", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse array in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Access pattern", [["seq", "Sequential"], ["rand", "Random"]], "seq")],
    {
      prompt: "What makes array index O(1)?",
      options: ["Hashing the value", "Fixed element size and base address", "Sorting first"],
      answer: 1,
      explain: "Address = base + i × size.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "seq")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Array",
          focus: choiceMap.mode ?? "seq",
          hop: step,
          packet: "Array",
          caption: "Index into contiguous memory in O(1).",
          detail: `Interactive control: Access pattern.`,
          kind: "array",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Contiguous layout", "Index arithmetic", "Cache-friendly scans"],
      ),
    ["Contiguous layout", "Index arithmetic", "Cache-friendly scans"],
  ),
  lesson(
    "dsa-list",
    "Follow pointers when size changes often.",
    "structure",
    [
      ["real", "Real world", "Where linked list shows up", "A concrete product moment that needs linked list.", "Teams hit this when users or jobs depend on correct linked list behavior under load and failure.", "The scene cast for linked list."],
      ["why", "Why", "Why linked list exists", "Follow pointers when size changes often.", "Without a clear approach, systems guess, block, or lose data. Linked list names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How linked list works", "Follow the internal steps that implement linked list.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When linked list goes wrong", "Stress the operation control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of linked list", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse linked list in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Operation", [["insert", "Insert head"], ["scan", "Scan"]], "insert")],
    {
      prompt: "Linked list insert at head is typically:",
      options: ["O(n)", "O(1) with a head pointer", "O(log n)"],
      answer: 1,
      explain: "Update one or two pointers; no shifting.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "insert")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Linked list",
          focus: choiceMap.mode ?? "insert",
          hop: step,
          packet: "Linked list",
          caption: "Follow pointers when size changes often.",
          detail: `Interactive control: Operation.`,
          kind: "list",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Nodes and next pointers", "O(1) head insert", "No random access"],
      ),
    ["Nodes and next pointers", "O(1) head insert", "No random access"],
  ),
  lesson(
    "dsa-stack",
    "Last-in first-out for nested work.",
    "structure",
    [
      ["real", "Real world", "Where call stack shows up", "A concrete product moment that needs call stack.", "Teams hit this when users or jobs depend on correct call stack behavior under load and failure.", "The scene cast for call stack."],
      ["why", "Why", "Why call stack exists", "Last-in first-out for nested work.", "Without a clear approach, systems guess, block, or lose data. Call stack names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How call stack works", "Follow the internal steps that implement call stack.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When call stack goes wrong", "Stress the action control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of call stack", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse call stack in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Action", [["push", "Push"], ["pop", "Pop"]], "push")],
    {
      prompt: "A call stack stores:",
      options: ["Network routes", "Return addresses and locals", "Disk blocks only"],
      answer: 1,
      explain: "Each call pushes a frame; return pops.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "push")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Call stack",
          focus: choiceMap.mode ?? "push",
          hop: step,
          packet: "Call stack",
          caption: "Last-in first-out for nested work.",
          detail: `Interactive control: Action.`,
          kind: "stack",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["LIFO discipline", "Call frames", "Overflow risk"],
      ),
    ["LIFO discipline", "Call frames", "Overflow risk"],
  ),
  lesson(
    "dsa-queue",
    "First-in first-out for fair waiting.",
    "structure",
    [
      ["real", "Real world", "Where queue shows up", "A concrete product moment that needs queue.", "Teams hit this when users or jobs depend on correct queue behavior under load and failure.", "The scene cast for queue."],
      ["why", "Why", "Why queue exists", "First-in first-out for fair waiting.", "Without a clear approach, systems guess, block, or lose data. Queue names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How queue works", "Follow the internal steps that implement queue.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When queue goes wrong", "Stress the action control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of queue", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse queue in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Action", [["enqueue", "Enqueue"], ["dequeue", "Dequeue"]], "enqueue")],
    {
      prompt: "Queues serve which order?",
      options: ["LIFO", "FIFO", "Random"],
      answer: 1,
      explain: "Front leaves first; back accepts new work.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "enqueue")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Queue",
          focus: choiceMap.mode ?? "enqueue",
          hop: step,
          packet: "Queue",
          caption: "First-in first-out for fair waiting.",
          detail: `Interactive control: Action.`,
          kind: "queue",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["FIFO order", "Producers and consumers", "Buffering"],
      ),
    ["FIFO order", "Producers and consumers", "Buffering"],
  ),
  lesson(
    "dsa-hash",
    "Average O(1) lookup via a hash function.",
    "structure",
    [
      ["real", "Real world", "Where hash table shows up", "A concrete product moment that needs hash table.", "Teams hit this when users or jobs depend on correct hash table behavior under load and failure.", "The scene cast for hash table."],
      ["why", "Why", "Why hash table exists", "Average O(1) lookup via a hash function.", "Without a clear approach, systems guess, block, or lose data. Hash table names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How hash table works", "Follow the internal steps that implement hash table.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When hash table goes wrong", "Stress the load control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of hash table", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse hash table in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Load", [["light", "Light"], ["heavy", "Heavy"]], "light")],
    {
      prompt: "A good hash table aims for:",
      options: ["Sorted order always", "Uniform bucket spread", "O(n) average get"],
      answer: 1,
      explain: "Uniform hashing keeps chains short.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "light")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Hash table",
          focus: choiceMap.mode ?? "light",
          hop: step,
          packet: "Hash table",
          caption: "Average O(1) lookup via a hash function.",
          detail: `Interactive control: Load.`,
          kind: "hash",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Hash then bucket", "Collisions", "Load factor"],
      ),
    ["Hash then bucket", "Collisions", "Load factor"],
  ),
  lesson(
    "dsa-search",
    "Halve a sorted range each comparison.",
    "structure",
    [
      ["real", "Real world", "Where binary search shows up", "A concrete product moment that needs binary search.", "Teams hit this when users or jobs depend on correct binary search behavior under load and failure.", "The scene cast for binary search."],
      ["why", "Why", "Why binary search exists", "Halve a sorted range each comparison.", "Without a clear approach, systems guess, block, or lose data. Binary search names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How binary search works", "Follow the internal steps that implement binary search.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When binary search goes wrong", "Stress the target control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of binary search", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse binary search in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Target", [["mid", "Middle value"], ["edge", "Edge value"]], "mid")],
    {
      prompt: "Binary search requires:",
      options: ["A hash table", "Random access on sorted data", "A linked list"],
      answer: 1,
      explain: "Sorted array (or equivalent) with mid picks.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "mid")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Binary search",
          focus: choiceMap.mode ?? "mid",
          hop: step,
          packet: "Binary search",
          caption: "Halve a sorted range each comparison.",
          detail: `Interactive control: Target.`,
          kind: "search",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Sorted invariant", "Halving", "Logarithmic steps"],
      ),
    ["Sorted invariant", "Halving", "Logarithmic steps"],
  ),
  lesson(
    "dsa-bst",
    "Ordered tree: left < node < right.",
    "structure",
    [
      ["real", "Real world", "Where binary search tree shows up", "A concrete product moment that needs binary search tree.", "Teams hit this when users or jobs depend on correct binary search tree behavior under load and failure.", "The scene cast for binary search tree."],
      ["why", "Why", "Why binary search tree exists", "Ordered tree: left < node < right.", "Without a clear approach, systems guess, block, or lose data. Binary search tree names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How binary search tree works", "Follow the internal steps that implement binary search tree.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When binary search tree goes wrong", "Stress the walk control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of binary search tree", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse binary search tree in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Walk", [["search", "Search"], ["insert", "Insert"]], "search")],
    {
      prompt: "BST search follows:",
      options: ["Only parent links upward", "Left/right by comparison", "Hash buckets"],
      answer: 1,
      explain: "Compare and branch until found or null.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "search")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Binary search tree",
          focus: choiceMap.mode ?? "search",
          hop: step,
          packet: "Binary search tree",
          caption: "Ordered tree: left < node < right.",
          detail: `Interactive control: Walk.`,
          kind: "bst",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Ordering invariant", "Search path", "Balance matters"],
      ),
    ["Ordering invariant", "Search path", "Balance matters"],
  ),
  lesson(
    "dsa-bfs",
    "Explore level by level with a queue.",
    "structure",
    [
      ["real", "Real world", "Where breadth-first search shows up", "A concrete product moment that needs breadth-first search.", "Teams hit this when users or jobs depend on correct breadth-first search behavior under load and failure.", "The scene cast for breadth-first search."],
      ["why", "Why", "Why breadth-first search exists", "Explore level by level with a queue.", "Without a clear approach, systems guess, block, or lose data. Breadth-first search names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How breadth-first search works", "Follow the internal steps that implement breadth-first search.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When breadth-first search goes wrong", "Stress the start control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of breadth-first search", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse breadth-first search in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Start", [["s", "From S"], ["deep", "Prefer depth"]], "s")],
    {
      prompt: "BFS uses which structure?",
      options: ["Stack", "Queue", "Heap only"],
      answer: 1,
      explain: "Enqueue neighbors; dequeue frontier.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "s")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Breadth-first search",
          focus: choiceMap.mode ?? "s",
          hop: step,
          packet: "Breadth-first search",
          caption: "Explore level by level with a queue.",
          detail: `Interactive control: Start.`,
          kind: "bfs",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Frontier queue", "Layers", "Shortest hops on unweighted graphs"],
      ),
    ["Frontier queue", "Layers", "Shortest hops on unweighted graphs"],
  ),
  lesson(
    "dsa-merge",
    "Divide, sort halves, merge stably.",
    "structure",
    [
      ["real", "Real world", "Where merge sort shows up", "A concrete product moment that needs merge sort.", "Teams hit this when users or jobs depend on correct merge sort behavior under load and failure.", "The scene cast for merge sort."],
      ["why", "Why", "Why merge sort exists", "Divide, sort halves, merge stably.", "Without a clear approach, systems guess, block, or lose data. Merge sort names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How merge sort works", "Follow the internal steps that implement merge sort.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When merge sort goes wrong", "Stress the size control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of merge sort", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse merge sort in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Size", [["small", "n=6"], ["large", "n=12"]], "small")],
    {
      prompt: "Merge sort worst case is:",
      options: ["O(n)", "O(n log n)", "O(n²)"],
      answer: 1,
      explain: "Divide log n times; merge O(n) each level.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "small")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Merge sort",
          focus: choiceMap.mode ?? "small",
          hop: step,
          packet: "Merge sort",
          caption: "Divide, sort halves, merge stably.",
          detail: `Interactive control: Size.`,
          kind: "merge",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Divide and conquer", "Stable merge", "Extra buffer"],
      ),
    ["Divide and conquer", "Stable merge", "Extra buffer"],
  ),
  lesson(
    "dsa-heap",
    "Parent beats children for priority.",
    "structure",
    [
      ["real", "Real world", "Where heap shows up", "A concrete product moment that needs heap.", "Teams hit this when users or jobs depend on correct heap behavior under load and failure.", "The scene cast for heap."],
      ["why", "Why", "Why heap exists", "Parent beats children for priority.", "Without a clear approach, systems guess, block, or lose data. Heap names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How heap works", "Follow the internal steps that implement heap.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When heap goes wrong", "Stress the op control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of heap", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse heap in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Op", [["insert", "Insert"], ["extract", "Extract-min"]], "extract")],
    {
      prompt: "A binary heap is commonly stored in:",
      options: ["A linked list of trees", "An array", "A hash set"],
      answer: 1,
      explain: "Index math replaces pointers.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "extract")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Heap",
          focus: choiceMap.mode ?? "extract",
          hop: step,
          packet: "Heap",
          caption: "Parent beats children for priority.",
          detail: `Interactive control: Op.`,
          kind: "heap",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Heap property", "Array layout", "Priority extraction"],
      ),
    ["Heap property", "Array layout", "Priority extraction"],
  ),
];
