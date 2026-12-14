import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const systemDesignLessons: StudioSpec[] = [
  lesson(
    "sd-short",
    "Understand how short link works in production systems.",
    "service",
    [
      ["real", "Real world", "Where short link shows up", "A concrete product moment that needs short link.", "Teams hit this when users or jobs depend on correct short link behavior under load and failure.", "The scene cast for short link."],
      ["why", "Why", "Why short link exists", "Understand how short link works in production systems.", "Without a clear approach, systems guess, block, or lose data. Short link names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How short link works", "Follow the internal steps that implement short link.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When short link goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of short link", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse short link in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Short link?",
      options: ["Solve the real problem behind short link", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Short link exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Short link",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Short link",
          caption: "Understand how short link works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "short",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What short link is", "Where it appears", "What fails without it"],
      ),
    ["What short link is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-feed",
    "Understand how feed works in production systems.",
    "service",
    [
      ["real", "Real world", "Where feed shows up", "A concrete product moment that needs feed.", "Teams hit this when users or jobs depend on correct feed behavior under load and failure.", "The scene cast for feed."],
      ["why", "Why", "Why feed exists", "Understand how feed works in production systems.", "Without a clear approach, systems guess, block, or lose data. Feed names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How feed works", "Follow the internal steps that implement feed.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When feed goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of feed", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse feed in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Feed?",
      options: ["Solve the real problem behind feed", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Feed exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Feed",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Feed",
          caption: "Understand how feed works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "feed",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What feed is", "Where it appears", "What fails without it"],
      ),
    ["What feed is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-rate",
    "Understand how rate limit works in production systems.",
    "service",
    [
      ["real", "Real world", "Where rate limit shows up", "A concrete product moment that needs rate limit.", "Teams hit this when users or jobs depend on correct rate limit behavior under load and failure.", "The scene cast for rate limit."],
      ["why", "Why", "Why rate limit exists", "Understand how rate limit works in production systems.", "Without a clear approach, systems guess, block, or lose data. Rate limit names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How rate limit works", "Follow the internal steps that implement rate limit.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When rate limit goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of rate limit", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse rate limit in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Rate limit?",
      options: ["Solve the real problem behind rate limit", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Rate limit exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Rate limit",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Rate limit",
          caption: "Understand how rate limit works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "rate",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What rate limit is", "Where it appears", "What fails without it"],
      ),
    ["What rate limit is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-chat",
    "Understand how chat delivery works in production systems.",
    "service",
    [
      ["real", "Real world", "Where chat delivery shows up", "A concrete product moment that needs chat delivery.", "Teams hit this when users or jobs depend on correct chat delivery behavior under load and failure.", "The scene cast for chat delivery."],
      ["why", "Why", "Why chat delivery exists", "Understand how chat delivery works in production systems.", "Without a clear approach, systems guess, block, or lose data. Chat delivery names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How chat delivery works", "Follow the internal steps that implement chat delivery.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When chat delivery goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of chat delivery", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse chat delivery in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Chat delivery?",
      options: ["Solve the real problem behind chat delivery", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Chat delivery exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Chat delivery",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Chat delivery",
          caption: "Understand how chat delivery works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "chat",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What chat delivery is", "Where it appears", "What fails without it"],
      ),
    ["What chat delivery is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-search",
    "Understand how search index works in production systems.",
    "service",
    [
      ["real", "Real world", "Where search index shows up", "A concrete product moment that needs search index.", "Teams hit this when users or jobs depend on correct search index behavior under load and failure.", "The scene cast for search index."],
      ["why", "Why", "Why search index exists", "Understand how search index works in production systems.", "Without a clear approach, systems guess, block, or lose data. Search index names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How search index works", "Follow the internal steps that implement search index.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When search index goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of search index", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse search index in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Search index?",
      options: ["Solve the real problem behind search index", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Search index exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Search index",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Search index",
          caption: "Understand how search index works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "search",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What search index is", "Where it appears", "What fails without it"],
      ),
    ["What search index is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-upload",
    "Understand how upload and edge works in production systems.",
    "service",
    [
      ["real", "Real world", "Where upload and edge shows up", "A concrete product moment that needs upload and edge.", "Teams hit this when users or jobs depend on correct upload and edge behavior under load and failure.", "The scene cast for upload and edge."],
      ["why", "Why", "Why upload and edge exists", "Understand how upload and edge works in production systems.", "Without a clear approach, systems guess, block, or lose data. Upload and edge names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How upload and edge works", "Follow the internal steps that implement upload and edge.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When upload and edge goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of upload and edge", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse upload and edge in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Upload and edge?",
      options: ["Solve the real problem behind upload and edge", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Upload and edge exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Upload and edge",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Upload and edge",
          caption: "Understand how upload and edge works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "upload",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What upload and edge is", "Where it appears", "What fails without it"],
      ),
    ["What upload and edge is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-idempotent",
    "Understand how idempotent request works in production systems.",
    "service",
    [
      ["real", "Real world", "Where idempotent request shows up", "A concrete product moment that needs idempotent request.", "Teams hit this when users or jobs depend on correct idempotent request behavior under load and failure.", "The scene cast for idempotent request."],
      ["why", "Why", "Why idempotent request exists", "Understand how idempotent request works in production systems.", "Without a clear approach, systems guess, block, or lose data. Idempotent request names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How idempotent request works", "Follow the internal steps that implement idempotent request.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When idempotent request goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of idempotent request", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse idempotent request in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Idempotent request?",
      options: ["Solve the real problem behind idempotent request", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Idempotent request exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Idempotent request",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Idempotent request",
          caption: "Understand how idempotent request works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "idempotent",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What idempotent request is", "Where it appears", "What fails without it"],
      ),
    ["What idempotent request is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-ring",
    "Understand how hash ring works in production systems.",
    "service",
    [
      ["real", "Real world", "Where hash ring shows up", "A concrete product moment that needs hash ring.", "Teams hit this when users or jobs depend on correct hash ring behavior under load and failure.", "The scene cast for hash ring."],
      ["why", "Why", "Why hash ring exists", "Understand how hash ring works in production systems.", "Without a clear approach, systems guess, block, or lose data. Hash ring names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How hash ring works", "Follow the internal steps that implement hash ring.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When hash ring goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of hash ring", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse hash ring in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Hash ring?",
      options: ["Solve the real problem behind hash ring", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Hash ring exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Hash ring",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Hash ring",
          caption: "Understand how hash ring works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "ring",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What hash ring is", "Where it appears", "What fails without it"],
      ),
    ["What hash ring is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-pressure",
    "Understand how backpressure works in production systems.",
    "service",
    [
      ["real", "Real world", "Where backpressure shows up", "A concrete product moment that needs backpressure.", "Teams hit this when users or jobs depend on correct backpressure behavior under load and failure.", "The scene cast for backpressure."],
      ["why", "Why", "Why backpressure exists", "Understand how backpressure works in production systems.", "Without a clear approach, systems guess, block, or lose data. Backpressure names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How backpressure works", "Follow the internal steps that implement backpressure.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When backpressure goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of backpressure", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse backpressure in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Backpressure?",
      options: ["Solve the real problem behind backpressure", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Backpressure exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Backpressure",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Backpressure",
          caption: "Understand how backpressure works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "pressure",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What backpressure is", "Where it appears", "What fails without it"],
      ),
    ["What backpressure is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sd-reads",
    "Understand how read your writes works in production systems.",
    "service",
    [
      ["real", "Real world", "Where read your writes shows up", "A concrete product moment that needs read your writes.", "Teams hit this when users or jobs depend on correct read your writes behavior under load and failure.", "The scene cast for read your writes."],
      ["why", "Why", "Why read your writes exists", "Understand how read your writes works in production systems.", "Without a clear approach, systems guess, block, or lose data. Read your writes names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How read your writes works", "Follow the internal steps that implement read your writes.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When read your writes goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of read your writes", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse read your writes in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Read your writes?",
      options: ["Solve the real problem behind read your writes", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Read your writes exists to solve a concrete reliability or product constraint.",
    },
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${choiceMap.mode} · step ${step + 1} · p=${progress.toFixed(2)}`
          : `Step ${step + 1}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "typical")],
          ["Progress", progress.toFixed(2)],
        ],
        {
          title: "Read your writes",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Read your writes",
          caption: "Understand how read your writes works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "reads",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What read your writes is", "Where it appears", "What fails without it"],
      ),
    ["What read your writes is", "Where it appears", "What fails without it"],
  ),
];
