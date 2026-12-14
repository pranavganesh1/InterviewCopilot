import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const databaseLessons: StudioSpec[] = [
  lesson(
    "db-pages",
    "Tables live as fixed-size pages on disk.",
    "table",
    [
      ["real", "Real world", "Where table pages shows up", "A concrete product moment that needs table pages.", "Teams hit this when users or jobs depend on correct table pages behavior under load and failure.", "The scene cast for table pages."],
      ["why", "Why", "Why table pages exists", "Tables live as fixed-size pages on disk.", "Without a clear approach, systems guess, block, or lose data. Table pages names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How table pages works", "Follow the internal steps that implement table pages.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When table pages goes wrong", "Stress the page size control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of table pages", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse table pages in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Page size", [["4k", "4 KiB"], ["16k", "16 KiB"]], "4k")],
    {
      prompt: "Why pages?",
      options: ["One row per file always", "Amortize I/O in blocks", "Avoid indexes"],
      answer: 1,
      explain: "Disk and buffer pool move pages, not single bytes.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "4k")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Table pages",
          focus: choiceMap.mode ?? "4k",
          hop: step,
          packet: "Table pages",
          caption: "Tables live as fixed-size pages on disk.",
          detail: `Interactive control: Page size.`,
          kind: "pages",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Page layout", "Buffer pool", "Row packing"],
      ),
    ["Page layout", "Buffer pool", "Row packing"],
  ),
  lesson(
    "db-btree",
    "Indexes navigate sorted keys in logarithmic I/O.",
    "table",
    [
      ["real", "Real world", "Where b-tree index shows up", "A concrete product moment that needs b-tree index.", "Teams hit this when users or jobs depend on correct b-tree index behavior under load and failure.", "The scene cast for b-tree index."],
      ["why", "Why", "Why b-tree index exists", "Indexes navigate sorted keys in logarithmic I/O.", "Without a clear approach, systems guess, block, or lose data. B-tree index names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How b-tree index works", "Follow the internal steps that implement b-tree index.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When b-tree index goes wrong", "Stress the lookup control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of b-tree index", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse b-tree index in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Lookup", [["eq", "Equality"], ["range", "Range"]], "eq")],
    {
      prompt: "B-tree fanout mainly reduces:",
      options: ["CPU registers", "Tree height / I/Os", "Network RTT"],
      answer: 1,
      explain: "Wide nodes → fewer levels.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "eq")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "B-tree index",
          focus: choiceMap.mode ?? "eq",
          hop: step,
          packet: "B-tree index",
          caption: "Indexes navigate sorted keys in logarithmic I/O.",
          detail: `Interactive control: Lookup.`,
          kind: "btree",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Sorted keys", "Fanout", "Leaf row pointers"],
      ),
    ["Sorted keys", "Fanout", "Leaf row pointers"],
  ),
  lesson(
    "db-plan",
    "The optimizer chooses how to touch data.",
    "table",
    [
      ["real", "Real world", "Where query plan shows up", "A concrete product moment that needs query plan.", "Teams hit this when users or jobs depend on correct query plan behavior under load and failure.", "The scene cast for query plan."],
      ["why", "Why", "Why query plan exists", "The optimizer chooses how to touch data.", "Without a clear approach, systems guess, block, or lose data. Query plan names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How query plan works", "Follow the internal steps that implement query plan.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When query plan goes wrong", "Stress the plan control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of query plan", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse query plan in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Plan", [["seq", "Seq scan"], ["idx", "Index"]], "idx")],
    {
      prompt: "EXPLAIN shows:",
      options: ["Only the SQL text", "Chosen operators and costs", "OS page tables"],
      answer: 1,
      explain: "Compare estimated costs of paths.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "idx")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Query plan",
          focus: choiceMap.mode ?? "idx",
          hop: step,
          packet: "Query plan",
          caption: "The optimizer chooses how to touch data.",
          detail: `Interactive control: Plan.`,
          kind: "plan",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Operators", "Cost model", "Indexes vs scans"],
      ),
    ["Operators", "Cost model", "Indexes vs scans"],
  ),
  lesson(
    "db-join",
    "Combine rows that match a predicate.",
    "table",
    [
      ["real", "Real world", "Where join shows up", "A concrete product moment that needs join.", "Teams hit this when users or jobs depend on correct join behavior under load and failure.", "The scene cast for join."],
      ["why", "Why", "Why join exists", "Combine rows that match a predicate.", "Without a clear approach, systems guess, block, or lose data. Join names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How join works", "Follow the internal steps that implement join.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When join goes wrong", "Stress the strategy control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of join", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse join in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Strategy", [["hash", "Hash join"], ["nested", "Nested loop"]], "hash")],
    {
      prompt: "Hash join builds a hash on:",
      options: ["The probe side always", "Typically the smaller build input", "Only primary keys"],
      answer: 1,
      explain: "Build then probe.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "hash")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Join",
          focus: choiceMap.mode ?? "hash",
          hop: step,
          packet: "Join",
          caption: "Combine rows that match a predicate.",
          detail: `Interactive control: Strategy.`,
          kind: "join",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Join keys", "Build/probe", "Cardinality"],
      ),
    ["Join keys", "Build/probe", "Cardinality"],
  ),
  lesson(
    "db-wal",
    "Log intent before durable page writes.",
    "table",
    [
      ["real", "Real world", "Where write-ahead log shows up", "A concrete product moment that needs write-ahead log.", "Teams hit this when users or jobs depend on correct write-ahead log behavior under load and failure.", "The scene cast for write-ahead log."],
      ["why", "Why", "Why write-ahead log exists", "Log intent before durable page writes.", "Without a clear approach, systems guess, block, or lose data. Write-ahead log names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How write-ahead log works", "Follow the internal steps that implement write-ahead log.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When write-ahead log goes wrong", "Stress the commit control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of write-ahead log", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse write-ahead log in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Commit", [["ok", "Commit"], ["crash", "Crash before flush"]], "ok")],
    {
      prompt: "WAL primary goal is:",
      options: ["Faster SELECTs", "Crash recovery / durability", "Compression"],
      answer: 1,
      explain: "Redo from log after crash.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "ok")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Write-ahead log",
          focus: choiceMap.mode ?? "ok",
          hop: step,
          packet: "Write-ahead log",
          caption: "Log intent before durable page writes.",
          detail: `Interactive control: Commit.`,
          kind: "wal",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Log before data", "Durability", "Recovery"],
      ),
    ["Log before data", "Durability", "Recovery"],
  ),
  lesson(
    "db-isolation",
    "Control what concurrent transactions see.",
    "table",
    [
      ["real", "Real world", "Where isolation shows up", "A concrete product moment that needs isolation.", "Teams hit this when users or jobs depend on correct isolation behavior under load and failure.", "The scene cast for isolation."],
      ["why", "Why", "Why isolation exists", "Control what concurrent transactions see.", "Without a clear approach, systems guess, block, or lose data. Isolation names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How isolation works", "Follow the internal steps that implement isolation.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When isolation goes wrong", "Stress the level control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of isolation", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse isolation in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Level", [["rc", "Read committed"], ["ser", "Serializable"]], "rc")],
    {
      prompt: "Isolation prevents:",
      options: ["Disk full errors", "Certain concurrent anomalies", "DNS failures"],
      answer: 1,
      explain: "Higher isolation → fewer anomalies, more waiting.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "rc")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Isolation",
          focus: choiceMap.mode ?? "rc",
          hop: step,
          packet: "Isolation",
          caption: "Control what concurrent transactions see.",
          detail: `Interactive control: Level.`,
          kind: "isolation",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Anomalies", "Levels", "Trade-offs"],
      ),
    ["Anomalies", "Levels", "Trade-offs"],
  ),
  lesson(
    "db-locks",
    "Serialize conflicting row access.",
    "table",
    [
      ["real", "Real world", "Where row locks shows up", "A concrete product moment that needs row locks.", "Teams hit this when users or jobs depend on correct row locks behavior under load and failure.", "The scene cast for row locks."],
      ["why", "Why", "Why row locks exists", "Serialize conflicting row access.", "Without a clear approach, systems guess, block, or lose data. Row locks names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How row locks works", "Follow the internal steps that implement row locks.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When row locks goes wrong", "Stress the mode control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of row locks", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse row locks in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Mode", [["shared", "Shared"], ["excl", "Exclusive"]], "excl")],
    {
      prompt: "Exclusive row lock blocks:",
      options: ["Readers and writers that conflict", "Only network I/O", "Checkpoints only"],
      answer: 0,
      explain: "Writers take exclusive; readers may share.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "excl")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Row locks",
          focus: choiceMap.mode ?? "excl",
          hop: step,
          packet: "Row locks",
          caption: "Serialize conflicting row access.",
          detail: `Interactive control: Mode.`,
          kind: "locks",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Lock modes", "Waiting", "Deadlock risk"],
      ),
    ["Lock modes", "Waiting", "Deadlock risk"],
  ),
  lesson(
    "db-replica",
    "Copies serve reads; primary takes writes.",
    "table",
    [
      ["real", "Real world", "Where primary and replica shows up", "A concrete product moment that needs primary and replica.", "Teams hit this when users or jobs depend on correct primary and replica behavior under load and failure.", "The scene cast for primary and replica."],
      ["why", "Why", "Why primary and replica exists", "Copies serve reads; primary takes writes.", "Without a clear approach, systems guess, block, or lose data. Primary and replica names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How primary and replica works", "Follow the internal steps that implement primary and replica.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When primary and replica goes wrong", "Stress the role control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of primary and replica", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse primary and replica in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Role", [["primary", "Primary"], ["replica", "Replica"]], "primary")],
    {
      prompt: "Async replicas may:",
      options: ["Always match primary instantly", "Lag behind primary", "Reject all reads"],
      answer: 1,
      explain: "Replication delay is real.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "primary")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Primary and replica",
          focus: choiceMap.mode ?? "primary",
          hop: step,
          packet: "Primary and replica",
          caption: "Copies serve reads; primary takes writes.",
          detail: `Interactive control: Role.`,
          kind: "replica",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Primary writes", "Replica reads", "Lag"],
      ),
    ["Primary writes", "Replica reads", "Lag"],
  ),
  lesson(
    "db-pool",
    "Reuse connections instead of reconnect storms.",
    "table",
    [
      ["real", "Real world", "Where connection pool shows up", "A concrete product moment that needs connection pool.", "Teams hit this when users or jobs depend on correct connection pool behavior under load and failure.", "The scene cast for connection pool."],
      ["why", "Why", "Why connection pool exists", "Reuse connections instead of reconnect storms.", "Without a clear approach, systems guess, block, or lose data. Connection pool names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How connection pool works", "Follow the internal steps that implement connection pool.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When connection pool goes wrong", "Stress the load control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of connection pool", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse connection pool in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Load", [["steady", "Steady"], ["burst", "Burst"]], "steady")],
    {
      prompt: "A pool limits:",
      options: ["SQL syntax", "Concurrent DB sessions", "Disk sector size"],
      answer: 1,
      explain: "Acquire, use, release.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "steady")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Connection pool",
          focus: choiceMap.mode ?? "steady",
          hop: step,
          packet: "Connection pool",
          caption: "Reuse connections instead of reconnect storms.",
          detail: `Interactive control: Load.`,
          kind: "pool",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Acquire/release", "Max size", "Wait vs fail"],
      ),
    ["Acquire/release", "Max size", "Wait vs fail"],
  ),
  lesson(
    "db-split",
    "Partition a large table by key ranges or hash.",
    "table",
    [
      ["real", "Real world", "Where splitting a table shows up", "A concrete product moment that needs splitting a table.", "Teams hit this when users or jobs depend on correct splitting a table behavior under load and failure.", "The scene cast for splitting a table."],
      ["why", "Why", "Why splitting a table exists", "Partition a large table by key ranges or hash.", "Without a clear approach, systems guess, block, or lose data. Splitting a table names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How splitting a table works", "Follow the internal steps that implement splitting a table.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When splitting a table goes wrong", "Stress the key control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of splitting a table", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse splitting a table in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Key", [["range", "Range"], ["hash", "Hash"]], "range")],
    {
      prompt: "Splitting helps when:",
      options: ["One page holds all rows forever", "Hot data exceeds one machine comfortably", "You delete indexes"],
      answer: 1,
      explain: "Each shard owns a key slice.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "range")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Splitting a table",
          focus: choiceMap.mode ?? "range",
          hop: step,
          packet: "Splitting a table",
          caption: "Partition a large table by key ranges or hash.",
          detail: `Interactive control: Key.`,
          kind: "split",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Shard key", "Routing", "Cross-shard cost"],
      ),
    ["Shard key", "Routing", "Cross-shard cost"],
  ),
];
