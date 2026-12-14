from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/lessons/studio"

SPECS = [
    (
        "dsa.ts",
        "dsaLessons",
        "structure",
        [
            ("dsa-array", "Open a contacts app and scan names in order.", "Array"),
            ("dsa-list", "Skip songs by following next pointers.", "Linked list"),
            ("dsa-stack", "Trace nested function calls returning home.", "Call stack"),
            ("dsa-queue", "Line up print jobs first-in first-out.", "Queue"),
            ("dsa-hash", "Look up a username in constant expected time.", "Hash table"),
            ("dsa-search", "Find a score in a sorted list by halving.", "Binary search"),
            ("dsa-bst", "Insert and find in an ordered tree.", "Binary search tree"),
            ("dsa-bfs", "Find the fewest hops between friends.", "Breadth-first search"),
            ("dsa-merge", "Sort exam scores by merging halves.", "Merge sort"),
            ("dsa-heap", "Always pick the highest priority task.", "Heap"),
        ],
    ),
    (
        "database.ts",
        "databaseLessons",
        "table",
        [
            ("db-pages", "Search products with SQL over paged rows.", "Table pages"),
            ("db-btree", "Find a row through an index tree.", "B-tree index"),
            ("db-plan", "Watch the optimizer pick a plan.", "Query plan"),
            ("db-join", "Join orders to customers.", "Join"),
            ("db-wal", "Commit safely with a write-ahead log.", "Write-ahead log"),
            ("db-isolation", "Keep checkouts from seeing half-writes.", "Isolation"),
            ("db-locks", "Two cashiers touch the same row.", "Row locks"),
            ("db-replica", "Read from a replica while primary writes.", "Primary and replica"),
            ("db-pool", "Reuse database connections under load.", "Connection pool"),
            ("db-split", "Split a huge table by user id.", "Splitting a table"),
        ],
    ),
    (
        "security.ts",
        "securityLessons",
        "network",
        [
            ("sec-verifier", "Store a password verifier, not the password.", "Stored verifier"),
            ("sec-session", "Keep a signed-in session with a cookie.", "Session cookie"),
            ("sec-query", "Keep user text out of raw SQL.", "Query and data"),
            ("sec-text", "Escape untrusted text on a page.", "Page and text"),
            ("sec-tls", "Watch TLS reach an encrypted channel.", "TLS states"),
            ("sec-cert", "Check the certificate name matches the site.", "Certificate name"),
            ("sec-firewall", "Allow only intended ports.", "Firewall"),
            ("sec-privilege", "Give a service the least access it needs.", "Least privilege"),
            ("sec-identity", "Verify who is calling the API.", "Check the identity"),
        ],
    ),
    (
        "ml.ts",
        "mlLessons",
        "model",
        [
            ("ml-step", "Train one step on a photo label.", "One training step"),
            ("ml-holdout", "Score on photos the model has not seen.", "Held-out set"),
            ("ml-overfit", "Spot memorization versus generalization.", "Overfitting"),
            ("ml-features", "Turn raw pixels into features.", "Features"),
            ("ml-threshold", "Pick a spam score cutoff.", "Threshold"),
            ("ml-forward", "Run a forward pass to a prediction.", "Forward pass"),
            ("ml-backward", "Update weights with one backward step.", "One backward step"),
            ("ml-neighbors", "Classify by nearby examples.", "Neighbors"),
            ("ml-serve", "Train offline, then serve online.", "Train and serve"),
            ("ml-batch", "Compare batch and single inference.", "Batch and single"),
        ],
    ),
    (
        "cloud.ts",
        "cloudLessons",
        "datahall",
        [
            ("cloud-balance", "Spread shoppers across servers.", "Load balancer"),
            ("cloud-replicas", "Scale stateless app replicas.", "Stateless replicas"),
            ("cloud-queue", "Buffer work on a queue.", "Queue"),
            ("cloud-objects", "Store images in object storage.", "Object storage"),
            ("cloud-leader", "Elect a leader for coordination.", "Leader"),
            ("cloud-lag", "See replica lag after writes.", "Replication lag"),
            ("cloud-cache", "Cache aside hot keys.", "Cache aside"),
            ("cloud-shard", "Shard data by key.", "Shard"),
            ("cloud-failover", "Fail over an unhealthy node.", "Failover"),
            ("cloud-region", "Serve from more than one region.", "Region"),
        ],
    ),
    (
        "systemDesign.ts",
        "systemDesignLessons",
        "service",
        [
            ("sd-short", "Design a short-link service.", "Short link"),
            ("sd-feed", "Build a home feed path.", "Feed"),
            ("sd-rate", "Rate-limit abusive clients.", "Rate limit"),
            ("sd-chat", "Deliver chat messages reliably.", "Chat delivery"),
            ("sd-search", "Index documents for search.", "Search index"),
            ("sd-upload", "Upload media to the edge.", "Upload and edge"),
            ("sd-idempotent", "Make payments idempotent.", "Idempotent request"),
            ("sd-ring", "Place keys on a hash ring.", "Hash ring"),
            ("sd-pressure", "Apply backpressure when overloaded.", "Backpressure"),
            ("sd-reads", "Read your own writes after an update.", "Read your writes"),
        ],
    ),
    (
        "softwareEng.ts",
        "softwareEngLessons",
        "delivery",
        [
            ("se-commit", "Follow a commit along the branch.", "Commit chain"),
            ("se-review", "Review a pull request before merge.", "Code review"),
            ("se-ci", "Run CI on every push.", "CI"),
            ("se-tests", "Layer unit and integration tests.", "Test layers"),
            ("se-deploy", "Deploy and roll back safely.", "Deploy and rollback"),
            ("se-flag", "Ship behind a feature flag.", "Feature flag"),
            ("se-log", "Trace one request through logs.", "One request's log"),
            ("se-contract", "Respect an API contract.", "API contract"),
            ("se-seam", "Introduce a test seam.", "Seam"),
            ("se-incident", "Walk an incident timeline.", "Incident timeline"),
        ],
    ),
]


def emit_lesson(lid: str, objective: str, title: str, env: str) -> str:
    return f"""  lesson(
    "{lid}",
    "{objective}",
    "{env}",
    [
      ["start", "Real world", "Start from life", "{objective}", "We begin with a situation you already recognize, then open the mechanism one step at a time.", "The everyday scene that makes this concept necessary."],
      ["what", "Idea", "What {title.lower()} is", "Name the concept clearly.", "{title} exists to solve a concrete problem in that situation. Definitions come after the need.", "The labeled mechanism in the visualization."],
      ["how", "Mechanism", "How it works inside", "Follow the interactive state as inputs change.", "Each control updates the picture, the numbers, and the explanation together.", "Live readouts beside the stage."],
      ["fail", "Failures", "What goes wrong", "See a failure or limit case.", "Misconceptions show up when the happy path is the only path taught.", "The failure highlight on the stage."],
      ["check", "Practice", "Check yourself", "Answer with the lesson in mind.", "Study checkpoints are practice, not interview scores.", "Checkpoint prompt."],
    ],
    [choice("mode", "Scenario dial", [["a", "Path A"], ["b", "Path B"]], "a")],
    {{
      prompt: "What is the main job of {title} in this lesson?",
      options: ["Decorate the UI only", "Solve the real-world problem shown in the opening", "Replace the operating system"],
      answer: 1,
      explain: "{title} is taught through a real scenario, not as decoration.",
    }},
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode === "b" ? "Alternate path highlighted." : "Primary path highlighted.",
        [
          ["Step", String(step + 1)],
          ["Mode", choiceMap.mode ?? "a"],
        ],
        {{
          title: "{title}",
          caption: "{objective}",
          detail: `mode=${{choiceMap.mode ?? "a"}}`,
          active: step,
          cursor: step,
          focus: "browser",
          hop: Math.min(5, step),
          packet: "{lid}",
          kind: "array",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
          pred: "label",
          sql: "SELECT * FROM products",
        }},
        ["Start from a real activity.", "{title} solves a concrete problem.", "Interactive controls update the picture."],
      ),
  ),"""


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    exports = ["networkLessons"]
    for fname, export, env, items in SPECS:
        body = [
            'import type { StudioSpec } from "../../engine/studio";',
            'import { choice, lesson, view } from "./helpers";',
            f"export const {export}: StudioSpec[] = [",
        ]
        for lid, objective, title in items:
            body.append(emit_lesson(lid, objective, title, env))
        body.append("];")
        body.append("")
        (OUT / fname).write_text("\n".join(body), encoding="utf-8")
        exports.append(export)
        print("wrote", fname, len(items))

    index = [
        'import type { StudioSpec } from "../../engine/studio";',
        'import { cloudLessons } from "./cloud";',
        'import { databaseLessons } from "./database";',
        'import { dsaLessons } from "./dsa";',
        'import { mlLessons } from "./ml";',
        'import { networkLessons } from "./networks";',
        'import { securityLessons } from "./security";',
        'import { softwareEngLessons } from "./softwareEng";',
        'import { systemDesignLessons } from "./systemDesign";',
        "",
        "export const STUDIO_LESSONS: StudioSpec[] = [",
        "  ...networkLessons,",
        "  ...dsaLessons,",
        "  ...databaseLessons,",
        "  ...securityLessons,",
        "  ...mlLessons,",
        "  ...cloudLessons,",
        "  ...systemDesignLessons,",
        "  ...softwareEngLessons,",
        "];",
        "",
        "export function studioById(id: string): StudioSpec | undefined {",
        "  return STUDIO_LESSONS.find((lesson) => lesson.id === id);",
        "}",
        "",
    ]
    (OUT / "index.ts").write_text("\n".join(index), encoding="utf-8")
    print("wrote index.ts", "exports", len(exports))


if __name__ == "__main__":
    main()
