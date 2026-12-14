import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const cloudLessons: StudioSpec[] = [
  lesson(
    "cloud-balance",
    "Spread requests across healthy backends.",
    "datahall",
    [
      ["real", "Real world", "Where load balancer shows up", "A concrete product moment that needs load balancer.", "Teams hit this when users or jobs depend on correct load balancer behavior under load and failure.", "The scene cast for load balancer."],
      ["why", "Why", "Why load balancer exists", "Spread requests across healthy backends.", "Without a clear approach, systems guess, block, or lose data. Load balancer names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How load balancer works", "Follow the internal steps that implement load balancer.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When load balancer goes wrong", "Stress the algo control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of load balancer", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse load balancer in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Algo", [["rr", "Round robin"], ["least", "Least conn"]], "rr")],
    {
      prompt: "Load balancer picks:",
      options: ["A DNS SOA record", "A backend instance", "A GPU kernel"],
      answer: 1,
      explain: "Health checks remove bad targets.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "rr")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Load balancer",
          focus: choiceMap.mode ?? "rr",
          hop: step,
          packet: "Load balancer",
          caption: "Spread requests across healthy backends.",
          detail: `Interactive control: Algo.`,
          kind: "balance",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["VIP", "Health", "Distribution"],
      ),
    ["VIP", "Health", "Distribution"],
  ),
  lesson(
    "cloud-replicas",
    "Run the same stateless code many times.",
    "datahall",
    [
      ["real", "Real world", "Where stateless replicas shows up", "A concrete product moment that needs stateless replicas.", "Teams hit this when users or jobs depend on correct stateless replicas behavior under load and failure.", "The scene cast for stateless replicas."],
      ["why", "Why", "Why stateless replicas exists", "Run the same stateless code many times.", "Without a clear approach, systems guess, block, or lose data. Stateless replicas names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How stateless replicas works", "Follow the internal steps that implement stateless replicas.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When stateless replicas goes wrong", "Stress the count control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of stateless replicas", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse stateless replicas in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Count", [["2", "2"], ["5", "5"]], "2")],
    {
      prompt: "Stateless replicas share:",
      options: ["Local disk as source of truth", "External state stores", "One PID"],
      answer: 1,
      explain: "Any replica can handle any request.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "2")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Stateless replicas",
          focus: choiceMap.mode ?? "2",
          hop: step,
          packet: "Stateless replicas",
          caption: "Run the same stateless code many times.",
          detail: `Interactive control: Count.`,
          kind: "replicas",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Horizontal scale", "Shared state", "Drain"],
      ),
    ["Horizontal scale", "Shared state", "Drain"],
  ),
  lesson(
    "cloud-queue",
    "Decouple producers from consumers.",
    "datahall",
    [
      ["real", "Real world", "Where queue shows up", "A concrete product moment that needs queue.", "Teams hit this when users or jobs depend on correct queue behavior under load and failure.", "The scene cast for queue."],
      ["why", "Why", "Why queue exists", "Decouple producers from consumers.", "Without a clear approach, systems guess, block, or lose data. Queue names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How queue works", "Follow the internal steps that implement queue.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When queue goes wrong", "Stress the depth control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of queue", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse queue in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Depth", [["low", "Short"], ["high", "Backlog"]], "low")],
    {
      prompt: "Queues help when:",
      options: ["Work arrives in bursts", "You need stricter CPU caches", "DNS is down only"],
      answer: 0,
      explain: "Buffer and smooth processing.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "low")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Queue",
          focus: choiceMap.mode ?? "low",
          hop: step,
          packet: "Queue",
          caption: "Decouple producers from consumers.",
          detail: `Interactive control: Depth.`,
          kind: "queue",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Enqueue", "Workers", "Backlog"],
      ),
    ["Enqueue", "Workers", "Backlog"],
  ),
  lesson(
    "cloud-objects",
    "Store opaque blobs by key.",
    "datahall",
    [
      ["real", "Real world", "Where object storage shows up", "A concrete product moment that needs object storage.", "Teams hit this when users or jobs depend on correct object storage behavior under load and failure.", "The scene cast for object storage."],
      ["why", "Why", "Why object storage exists", "Store opaque blobs by key.", "Without a clear approach, systems guess, block, or lose data. Object storage names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How object storage works", "Follow the internal steps that implement object storage.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When object storage goes wrong", "Stress the op control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of object storage", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse object storage in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Op", [["put", "PUT"], ["get", "GET"]], "put")],
    {
      prompt: "Object storage is ideal for:",
      options: ["Tiny row locks", "Large immutable blobs", "CPU registers"],
      answer: 1,
      explain: "Key → object bytes.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "put")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Object storage",
          focus: choiceMap.mode ?? "put",
          hop: step,
          packet: "Object storage",
          caption: "Store opaque blobs by key.",
          detail: `Interactive control: Op.`,
          kind: "objects",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Keys", "Durability", "CDN edge"],
      ),
    ["Keys", "Durability", "CDN edge"],
  ),
  lesson(
    "cloud-leader",
    "One writer coordinates replicas.",
    "datahall",
    [
      ["real", "Real world", "Where leader shows up", "A concrete product moment that needs leader.", "Teams hit this when users or jobs depend on correct leader behavior under load and failure.", "The scene cast for leader."],
      ["why", "Why", "Why leader exists", "One writer coordinates replicas.", "Without a clear approach, systems guess, block, or lose data. Leader names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How leader works", "Follow the internal steps that implement leader.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When leader goes wrong", "Stress the vote control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of leader", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse leader in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Vote", [["stable", "Stable"], ["election", "Election"]], "stable")],
    {
      prompt: "Leader election picks:",
      options: ["Any client browser", "One coordinator among peers", "A random packet"],
      answer: 1,
      explain: "Followers replicate leader decisions.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "stable")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Leader",
          focus: choiceMap.mode ?? "stable",
          hop: step,
          packet: "Leader",
          caption: "One writer coordinates replicas.",
          detail: `Interactive control: Vote.`,
          kind: "leader",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Leader", "Followers", "Failover"],
      ),
    ["Leader", "Followers", "Failover"],
  ),
  lesson(
    "cloud-lag",
    "Replicas trail the primary briefly.",
    "datahall",
    [
      ["real", "Real world", "Where replication lag shows up", "A concrete product moment that needs replication lag.", "Teams hit this when users or jobs depend on correct replication lag behavior under load and failure.", "The scene cast for replication lag."],
      ["why", "Why", "Why replication lag exists", "Replicas trail the primary briefly.", "Without a clear approach, systems guess, block, or lose data. Replication lag names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How replication lag works", "Follow the internal steps that implement replication lag.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When replication lag goes wrong", "Stress the mode control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of replication lag", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse replication lag in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Mode", [["sync", "Sync"], ["async", "Async"]], "async")],
    {
      prompt: "Async lag means reads may:",
      options: ["See stale data", "Always see future writes", "Crash the primary"],
      answer: 0,
      explain: "Measure and bound lag.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "async")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Replication lag",
          focus: choiceMap.mode ?? "async",
          hop: step,
          packet: "Replication lag",
          caption: "Replicas trail the primary briefly.",
          detail: `Interactive control: Mode.`,
          kind: "lag",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Replication delay", "Stale reads", "Monitoring"],
      ),
    ["Replication delay", "Stale reads", "Monitoring"],
  ),
  lesson(
    "cloud-cache",
    "Read through a fast layer beside the DB.",
    "datahall",
    [
      ["real", "Real world", "Where cache aside shows up", "A concrete product moment that needs cache aside.", "Teams hit this when users or jobs depend on correct cache aside behavior under load and failure.", "The scene cast for cache aside."],
      ["why", "Why", "Why cache aside exists", "Read through a fast layer beside the DB.", "Without a clear approach, systems guess, block, or lose data. Cache aside names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How cache aside works", "Follow the internal steps that implement cache aside.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When cache aside goes wrong", "Stress the result control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of cache aside", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse cache aside in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Result", [["hit", "Hit"], ["miss", "Miss"]], "hit")],
    {
      prompt: "Cache miss typically:",
      options: ["Skips the database", "Loads from source then fills cache", "Drops the request"],
      answer: 1,
      explain: "Aside pattern: get, else load, set.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "hit")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Cache aside",
          focus: choiceMap.mode ?? "hit",
          hop: step,
          packet: "Cache aside",
          caption: "Read through a fast layer beside the DB.",
          detail: `Interactive control: Result.`,
          kind: "cache",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Hit/miss", "TTL", "Invalidation"],
      ),
    ["Hit/miss", "TTL", "Invalidation"],
  ),
  lesson(
    "cloud-shard",
    "Partition data by key across nodes.",
    "datahall",
    [
      ["real", "Real world", "Where shard shows up", "A concrete product moment that needs shard.", "Teams hit this when users or jobs depend on correct shard behavior under load and failure.", "The scene cast for shard."],
      ["why", "Why", "Why shard exists", "Partition data by key across nodes.", "Without a clear approach, systems guess, block, or lose data. Shard names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How shard works", "Follow the internal steps that implement shard.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When shard goes wrong", "Stress the key control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of shard", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse shard in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Key", [["user", "user_id"], ["time", "time"]], "user")],
    {
      prompt: "Bad shard keys cause:",
      options: ["Perfect balance always", "Hot partitions", "Faster joins automatically"],
      answer: 1,
      explain: "Choose keys with even access.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "user")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Shard",
          focus: choiceMap.mode ?? "user",
          hop: step,
          packet: "Shard",
          caption: "Partition data by key across nodes.",
          detail: `Interactive control: Key.`,
          kind: "shard",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Shard key", "Hotspots", "Routing"],
      ),
    ["Shard key", "Hotspots", "Routing"],
  ),
  lesson(
    "cloud-failover",
    "Move traffic when a primary dies.",
    "datahall",
    [
      ["real", "Real world", "Where failover shows up", "A concrete product moment that needs failover.", "Teams hit this when users or jobs depend on correct failover behavior under load and failure.", "The scene cast for failover."],
      ["why", "Why", "Why failover exists", "Move traffic when a primary dies.", "Without a clear approach, systems guess, block, or lose data. Failover names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How failover works", "Follow the internal steps that implement failover.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When failover goes wrong", "Stress the event control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of failover", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse failover in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Event", [["healthy", "Healthy"], ["fail", "Fail primary"]], "healthy")],
    {
      prompt: "Failover aims to:",
      options: ["Keep accepting work on a standby", "Wipe all caches", "Disable DNS forever"],
      answer: 0,
      explain: "Detect, promote, promote.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "healthy")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Failover",
          focus: choiceMap.mode ?? "healthy",
          hop: step,
          packet: "Failover",
          caption: "Move traffic when a primary dies.",
          detail: `Interactive control: Event.`,
          kind: "failover",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Health", "Promote", "DNS/LB cutover"],
      ),
    ["Health", "Promote", "DNS/LB cutover"],
  ),
  lesson(
    "cloud-region",
    "Place compute near users or data laws.",
    "datahall",
    [
      ["real", "Real world", "Where region shows up", "A concrete product moment that needs region.", "Teams hit this when users or jobs depend on correct region behavior under load and failure.", "The scene cast for region."],
      ["why", "Why", "Why region exists", "Place compute near users or data laws.", "Without a clear approach, systems guess, block, or lose data. Region names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How region works", "Follow the internal steps that implement region.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When region goes wrong", "Stress the prefer control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of region", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse region in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Prefer", [["a", "Region A"], ["b", "Region B"]], "a")],
    {
      prompt: "Multi-region mainly trades:",
      options: ["Latency and isolation vs complexity", "Only font size", "CPU endianness"],
      answer: 0,
      explain: "Route users to a nearby region.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "a")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Region",
          focus: choiceMap.mode ?? "a",
          hop: step,
          packet: "Region",
          caption: "Place compute near users or data laws.",
          detail: `Interactive control: Prefer.`,
          kind: "region",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["Locality", "Failover region", "Consistency"],
      ),
    ["Locality", "Failover region", "Consistency"],
  ),
];
