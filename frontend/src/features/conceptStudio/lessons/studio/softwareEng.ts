import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const softwareEngLessons: StudioSpec[] = [
  lesson(
    "se-commit",
    "Understand how commit chain works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where commit chain shows up", "A concrete product moment that needs commit chain.", "Teams hit this when users or jobs depend on correct commit chain behavior under load and failure.", "The scene cast for commit chain."],
      ["why", "Why", "Why commit chain exists", "Understand how commit chain works in production systems.", "Without a clear approach, systems guess, block, or lose data. Commit chain names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How commit chain works", "Follow the internal steps that implement commit chain.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When commit chain goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of commit chain", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse commit chain in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Commit chain?",
      options: ["Solve the real problem behind commit chain", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Commit chain exists to solve a concrete reliability or product constraint.",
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
          title: "Commit chain",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Commit chain",
          caption: "Understand how commit chain works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "commit",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What commit chain is", "Where it appears", "What fails without it"],
      ),
    ["What commit chain is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-review",
    "Understand how code review works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where code review shows up", "A concrete product moment that needs code review.", "Teams hit this when users or jobs depend on correct code review behavior under load and failure.", "The scene cast for code review."],
      ["why", "Why", "Why code review exists", "Understand how code review works in production systems.", "Without a clear approach, systems guess, block, or lose data. Code review names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How code review works", "Follow the internal steps that implement code review.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When code review goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of code review", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse code review in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Code review?",
      options: ["Solve the real problem behind code review", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Code review exists to solve a concrete reliability or product constraint.",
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
          title: "Code review",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Code review",
          caption: "Understand how code review works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "review",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What code review is", "Where it appears", "What fails without it"],
      ),
    ["What code review is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-ci",
    "Understand how ci works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where ci shows up", "A concrete product moment that needs ci.", "Teams hit this when users or jobs depend on correct ci behavior under load and failure.", "The scene cast for ci."],
      ["why", "Why", "Why ci exists", "Understand how ci works in production systems.", "Without a clear approach, systems guess, block, or lose data. CI names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How ci works", "Follow the internal steps that implement ci.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When ci goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of ci", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse ci in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of CI?",
      options: ["Solve the real problem behind ci", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "CI exists to solve a concrete reliability or product constraint.",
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
          title: "CI",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "CI",
          caption: "Understand how ci works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "ci",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What ci is", "Where it appears", "What fails without it"],
      ),
    ["What ci is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-tests",
    "Understand how test layers works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where test layers shows up", "A concrete product moment that needs test layers.", "Teams hit this when users or jobs depend on correct test layers behavior under load and failure.", "The scene cast for test layers."],
      ["why", "Why", "Why test layers exists", "Understand how test layers works in production systems.", "Without a clear approach, systems guess, block, or lose data. Test layers names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How test layers works", "Follow the internal steps that implement test layers.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When test layers goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of test layers", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse test layers in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Test layers?",
      options: ["Solve the real problem behind test layers", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Test layers exists to solve a concrete reliability or product constraint.",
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
          title: "Test layers",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Test layers",
          caption: "Understand how test layers works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "tests",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What test layers is", "Where it appears", "What fails without it"],
      ),
    ["What test layers is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-deploy",
    "Understand how deploy and rollback works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where deploy and rollback shows up", "A concrete product moment that needs deploy and rollback.", "Teams hit this when users or jobs depend on correct deploy and rollback behavior under load and failure.", "The scene cast for deploy and rollback."],
      ["why", "Why", "Why deploy and rollback exists", "Understand how deploy and rollback works in production systems.", "Without a clear approach, systems guess, block, or lose data. Deploy and rollback names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How deploy and rollback works", "Follow the internal steps that implement deploy and rollback.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When deploy and rollback goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of deploy and rollback", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse deploy and rollback in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Deploy and rollback?",
      options: ["Solve the real problem behind deploy and rollback", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Deploy and rollback exists to solve a concrete reliability or product constraint.",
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
          title: "Deploy and rollback",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Deploy and rollback",
          caption: "Understand how deploy and rollback works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "deploy",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What deploy and rollback is", "Where it appears", "What fails without it"],
      ),
    ["What deploy and rollback is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-flag",
    "Understand how feature flag works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where feature flag shows up", "A concrete product moment that needs feature flag.", "Teams hit this when users or jobs depend on correct feature flag behavior under load and failure.", "The scene cast for feature flag."],
      ["why", "Why", "Why feature flag exists", "Understand how feature flag works in production systems.", "Without a clear approach, systems guess, block, or lose data. Feature flag names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How feature flag works", "Follow the internal steps that implement feature flag.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When feature flag goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of feature flag", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse feature flag in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Feature flag?",
      options: ["Solve the real problem behind feature flag", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Feature flag exists to solve a concrete reliability or product constraint.",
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
          title: "Feature flag",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Feature flag",
          caption: "Understand how feature flag works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "flag",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What feature flag is", "Where it appears", "What fails without it"],
      ),
    ["What feature flag is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-log",
    "Understand how one request's log works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where one request's log shows up", "A concrete product moment that needs one request's log.", "Teams hit this when users or jobs depend on correct one request's log behavior under load and failure.", "The scene cast for one request's log."],
      ["why", "Why", "Why one request's log exists", "Understand how one request's log works in production systems.", "Without a clear approach, systems guess, block, or lose data. One request's log names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How one request's log works", "Follow the internal steps that implement one request's log.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When one request's log goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of one request's log", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse one request's log in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of One request's log?",
      options: ["Solve the real problem behind one request's log", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "One request's log exists to solve a concrete reliability or product constraint.",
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
          title: "One request's log",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "One request's log",
          caption: "Understand how one request's log works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "log",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What one request's log is", "Where it appears", "What fails without it"],
      ),
    ["What one request's log is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-contract",
    "Understand how api contract works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where api contract shows up", "A concrete product moment that needs api contract.", "Teams hit this when users or jobs depend on correct api contract behavior under load and failure.", "The scene cast for api contract."],
      ["why", "Why", "Why api contract exists", "Understand how api contract works in production systems.", "Without a clear approach, systems guess, block, or lose data. API contract names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How api contract works", "Follow the internal steps that implement api contract.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When api contract goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of api contract", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse api contract in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of API contract?",
      options: ["Solve the real problem behind api contract", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "API contract exists to solve a concrete reliability or product constraint.",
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
          title: "API contract",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "API contract",
          caption: "Understand how api contract works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "contract",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What api contract is", "Where it appears", "What fails without it"],
      ),
    ["What api contract is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-seam",
    "Understand how seam works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where seam shows up", "A concrete product moment that needs seam.", "Teams hit this when users or jobs depend on correct seam behavior under load and failure.", "The scene cast for seam."],
      ["why", "Why", "Why seam exists", "Understand how seam works in production systems.", "Without a clear approach, systems guess, block, or lose data. Seam names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How seam works", "Follow the internal steps that implement seam.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When seam goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of seam", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse seam in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Seam?",
      options: ["Solve the real problem behind seam", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Seam exists to solve a concrete reliability or product constraint.",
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
          title: "Seam",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Seam",
          caption: "Understand how seam works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "seam",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What seam is", "Where it appears", "What fails without it"],
      ),
    ["What seam is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "se-incident",
    "Understand how incident timeline works in production systems.",
    "delivery",
    [
      ["real", "Real world", "Where incident timeline shows up", "A concrete product moment that needs incident timeline.", "Teams hit this when users or jobs depend on correct incident timeline behavior under load and failure.", "The scene cast for incident timeline."],
      ["why", "Why", "Why incident timeline exists", "Understand how incident timeline works in production systems.", "Without a clear approach, systems guess, block, or lose data. Incident timeline names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How incident timeline works", "Follow the internal steps that implement incident timeline.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When incident timeline goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of incident timeline", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse incident timeline in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Incident timeline?",
      options: ["Solve the real problem behind incident timeline", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Incident timeline exists to solve a concrete reliability or product constraint.",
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
          title: "Incident timeline",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Incident timeline",
          caption: "Understand how incident timeline works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "incident",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What incident timeline is", "Where it appears", "What fails without it"],
      ),
    ["What incident timeline is", "Where it appears", "What fails without it"],
  ),
];
