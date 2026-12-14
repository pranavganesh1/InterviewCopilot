import { choice, lesson, view } from "./helpers";
import type { StudioSpec } from "../../engine/studio";

export const securityLessons: StudioSpec[] = [
  lesson(
    "sec-verifier",
    "Understand how stored verifier works in production systems.",
    "table",
    [
      ["real", "Real world", "Where stored verifier shows up", "A concrete product moment that needs stored verifier.", "Teams hit this when users or jobs depend on correct stored verifier behavior under load and failure.", "The scene cast for stored verifier."],
      ["why", "Why", "Why stored verifier exists", "Understand how stored verifier works in production systems.", "Without a clear approach, systems guess, block, or lose data. Stored verifier names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How stored verifier works", "Follow the internal steps that implement stored verifier.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When stored verifier goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of stored verifier", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse stored verifier in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Stored verifier?",
      options: ["Solve the real problem behind stored verifier", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Stored verifier exists to solve a concrete reliability or product constraint.",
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
          title: "Stored verifier",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Stored verifier",
          caption: "Understand how stored verifier works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "verifier",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What stored verifier is", "Where it appears", "What fails without it"],
      ),
    ["What stored verifier is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-session",
    "Understand how session cookie works in production systems.",
    "network",
    [
      ["real", "Real world", "Where session cookie shows up", "A concrete product moment that needs session cookie.", "Teams hit this when users or jobs depend on correct session cookie behavior under load and failure.", "The scene cast for session cookie."],
      ["why", "Why", "Why session cookie exists", "Understand how session cookie works in production systems.", "Without a clear approach, systems guess, block, or lose data. Session cookie names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How session cookie works", "Follow the internal steps that implement session cookie.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When session cookie goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of session cookie", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse session cookie in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Session cookie?",
      options: ["Solve the real problem behind session cookie", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Session cookie exists to solve a concrete reliability or product constraint.",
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
          title: "Session cookie",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Session cookie",
          caption: "Understand how session cookie works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "session",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What session cookie is", "Where it appears", "What fails without it"],
      ),
    ["What session cookie is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-query",
    "Understand how query and data works in production systems.",
    "table",
    [
      ["real", "Real world", "Where query and data shows up", "A concrete product moment that needs query and data.", "Teams hit this when users or jobs depend on correct query and data behavior under load and failure.", "The scene cast for query and data."],
      ["why", "Why", "Why query and data exists", "Understand how query and data works in production systems.", "Without a clear approach, systems guess, block, or lose data. Query and data names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How query and data works", "Follow the internal steps that implement query and data.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When query and data goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of query and data", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse query and data in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Query and data?",
      options: ["Solve the real problem behind query and data", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Query and data exists to solve a concrete reliability or product constraint.",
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
          title: "Query and data",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Query and data",
          caption: "Understand how query and data works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "query",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What query and data is", "Where it appears", "What fails without it"],
      ),
    ["What query and data is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-text",
    "Understand how page and text works in production systems.",
    "structure",
    [
      ["real", "Real world", "Where page and text shows up", "A concrete product moment that needs page and text.", "Teams hit this when users or jobs depend on correct page and text behavior under load and failure.", "The scene cast for page and text."],
      ["why", "Why", "Why page and text exists", "Understand how page and text works in production systems.", "Without a clear approach, systems guess, block, or lose data. Page and text names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How page and text works", "Follow the internal steps that implement page and text.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When page and text goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of page and text", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse page and text in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Page and text?",
      options: ["Solve the real problem behind page and text", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Page and text exists to solve a concrete reliability or product constraint.",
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
          title: "Page and text",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Page and text",
          caption: "Understand how page and text works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "text",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What page and text is", "Where it appears", "What fails without it"],
      ),
    ["What page and text is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-tls",
    "Understand how tls states works in production systems.",
    "network",
    [
      ["real", "Real world", "Where tls states shows up", "A concrete product moment that needs tls states.", "Teams hit this when users or jobs depend on correct tls states behavior under load and failure.", "The scene cast for tls states."],
      ["why", "Why", "Why tls states exists", "Understand how tls states works in production systems.", "Without a clear approach, systems guess, block, or lose data. TLS states names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How tls states works", "Follow the internal steps that implement tls states.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When tls states goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of tls states", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse tls states in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of TLS states?",
      options: ["Solve the real problem behind tls states", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "TLS states exists to solve a concrete reliability or product constraint.",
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
          title: "TLS states",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "TLS states",
          caption: "Understand how tls states works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "tls",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What tls states is", "Where it appears", "What fails without it"],
      ),
    ["What tls states is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-cert",
    "Understand how certificate name works in production systems.",
    "network",
    [
      ["real", "Real world", "Where certificate name shows up", "A concrete product moment that needs certificate name.", "Teams hit this when users or jobs depend on correct certificate name behavior under load and failure.", "The scene cast for certificate name."],
      ["why", "Why", "Why certificate name exists", "Understand how certificate name works in production systems.", "Without a clear approach, systems guess, block, or lose data. Certificate name names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How certificate name works", "Follow the internal steps that implement certificate name.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When certificate name goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of certificate name", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse certificate name in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Certificate name?",
      options: ["Solve the real problem behind certificate name", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Certificate name exists to solve a concrete reliability or product constraint.",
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
          title: "Certificate name",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Certificate name",
          caption: "Understand how certificate name works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "cert",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What certificate name is", "Where it appears", "What fails without it"],
      ),
    ["What certificate name is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-firewall",
    "Understand how firewall works in production systems.",
    "network",
    [
      ["real", "Real world", "Where firewall shows up", "A concrete product moment that needs firewall.", "Teams hit this when users or jobs depend on correct firewall behavior under load and failure.", "The scene cast for firewall."],
      ["why", "Why", "Why firewall exists", "Understand how firewall works in production systems.", "Without a clear approach, systems guess, block, or lose data. Firewall names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How firewall works", "Follow the internal steps that implement firewall.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When firewall goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of firewall", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse firewall in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Firewall?",
      options: ["Solve the real problem behind firewall", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Firewall exists to solve a concrete reliability or product constraint.",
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
          title: "Firewall",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Firewall",
          caption: "Understand how firewall works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "firewall",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What firewall is", "Where it appears", "What fails without it"],
      ),
    ["What firewall is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-privilege",
    "Understand how least privilege works in production systems.",
    "service",
    [
      ["real", "Real world", "Where least privilege shows up", "A concrete product moment that needs least privilege.", "Teams hit this when users or jobs depend on correct least privilege behavior under load and failure.", "The scene cast for least privilege."],
      ["why", "Why", "Why least privilege exists", "Understand how least privilege works in production systems.", "Without a clear approach, systems guess, block, or lose data. Least privilege names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How least privilege works", "Follow the internal steps that implement least privilege.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When least privilege goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of least privilege", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse least privilege in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Least privilege?",
      options: ["Solve the real problem behind least privilege", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Least privilege exists to solve a concrete reliability or product constraint.",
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
          title: "Least privilege",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Least privilege",
          caption: "Understand how least privilege works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "privilege",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What least privilege is", "Where it appears", "What fails without it"],
      ),
    ["What least privilege is", "Where it appears", "What fails without it"],
  ),
  lesson(
    "sec-identity",
    "Understand how check the identity works in production systems.",
    "service",
    [
      ["real", "Real world", "Where check the identity shows up", "A concrete product moment that needs check the identity.", "Teams hit this when users or jobs depend on correct check the identity behavior under load and failure.", "The scene cast for check the identity."],
      ["why", "Why", "Why check the identity exists", "Understand how check the identity works in production systems.", "Without a clear approach, systems guess, block, or lose data. Check the identity names the mechanism that removes that guesswork.", "The labeled mechanism."],
      ["how", "How", "How check the identity works", "Follow the internal steps that implement check the identity.", "Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."],
      ["fail", "Failure", "When check the identity goes wrong", "Stress the scenario control and watch the failure mode.", "Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."],
      ["practice", "Practice", "Check your model of check the identity", "Answer from the mechanism, not the UI chrome.", "If you can explain the worked path and one failure, you can reuse check the identity in design interviews and on-call.", "Checkpoint."],
    ],
    [choice("mode", "Scenario", [["typical", "Typical path"], ["stress", "Under stress"]], "typical")],
    {
      prompt: "What is the core job of Check the identity?",
      options: ["Solve the real problem behind check the identity", "Only change CSS colors", "Disable logging forever"],
      answer: 0,
      explain: "Check the identity exists to solve a concrete reliability or product constraint.",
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
          title: "Check the identity",
          focus: choiceMap.mode ?? "typical",
          hop: step,
          packet: "Check the identity",
          caption: "Understand how check the identity works in production systems.",
          detail: `Interactive control: Scenario.`,
          kind: "identity",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        },
        ["What check the identity is", "Where it appears", "What fails without it"],
      ),
    ["What check the identity is", "Where it appears", "What fails without it"],
  ),
];
