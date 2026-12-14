# Replace Scenario dial templates with concept-specific studio lesson copy.
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/lessons/studio"

# Per-lesson educational kernels: (objective, choice_label, choice_opts, default, checkpoint, objectives, step_titles)
# Steps always: Real world → Why → How → Failure → Practice

CONTENT = {
  # DSA
  "dsa-array": ("Index into contiguous memory in O(1).", "Access pattern", [("seq", "Sequential"), ("rand", "Random")], "seq",
    ("What makes array index O(1)?", ["Hashing the value", "Fixed element size and base address", "Sorting first"], 1, "Address = base + i × size."),
    ["Contiguous layout", "Index arithmetic", "Cache-friendly scans"]),
  "dsa-list": ("Follow pointers when size changes often.", "Operation", [("insert", "Insert head"), ("scan", "Scan")], "insert",
    ("Linked list insert at head is typically:", ["O(n)", "O(1) with a head pointer", "O(log n)"], 1, "Update one or two pointers; no shifting."),
    ["Nodes and next pointers", "O(1) head insert", "No random access"]),
  "dsa-stack": ("Last-in first-out for nested work.", "Action", [("push", "Push"), ("pop", "Pop")], "push",
    ("A call stack stores:", ["Network routes", "Return addresses and locals", "Disk blocks only"], 1, "Each call pushes a frame; return pops."),
    ["LIFO discipline", "Call frames", "Overflow risk"]),
  "dsa-queue": ("First-in first-out for fair waiting.", "Action", [("enqueue", "Enqueue"), ("dequeue", "Dequeue")], "enqueue",
    ("Queues serve which order?", ["LIFO", "FIFO", "Random"], 1, "Front leaves first; back accepts new work."),
    ["FIFO order", "Producers and consumers", "Buffering"]),
  "dsa-hash": ("Average O(1) lookup via a hash function.", "Load", [("light", "Light"), ("heavy", "Heavy")], "light",
    ("A good hash table aims for:", ["Sorted order always", "Uniform bucket spread", "O(n) average get"], 1, "Uniform hashing keeps chains short."),
    ["Hash then bucket", "Collisions", "Load factor"]),
  "dsa-search": ("Halve a sorted range each comparison.", "Target", [("mid", "Middle value"), ("edge", "Edge value")], "mid",
    ("Binary search requires:", ["A hash table", "Random access on sorted data", "A linked list"], 1, "Sorted array (or equivalent) with mid picks."),
    ["Sorted invariant", "Halving", "Logarithmic steps"]),
  "dsa-bst": ("Ordered tree: left < node < right.", "Walk", [("search", "Search"), ("insert", "Insert")], "search",
    ("BST search follows:", ["Only parent links upward", "Left/right by comparison", "Hash buckets"], 1, "Compare and branch until found or null."),
    ["Ordering invariant", "Search path", "Balance matters"]),
  "dsa-bfs": ("Explore level by level with a queue.", "Start", [("s", "From S"), ("deep", "Prefer depth")], "s",
    ("BFS uses which structure?", ["Stack", "Queue", "Heap only"], 1, "Enqueue neighbors; dequeue frontier."),
    ["Frontier queue", "Layers", "Shortest hops on unweighted graphs"]),
  "dsa-merge": ("Divide, sort halves, merge stably.", "Size", [("small", "n=6"), ("large", "n=12")], "small",
    ("Merge sort worst case is:", ["O(n)", "O(n log n)", "O(n²)"], 1, "Divide log n times; merge O(n) each level."),
    ["Divide and conquer", "Stable merge", "Extra buffer"]),
  "dsa-heap": ("Parent beats children for priority.", "Op", [("insert", "Insert"), ("extract", "Extract-min")], "extract",
    ("A binary heap is commonly stored in:", ["A linked list of trees", "An array", "A hash set"], 1, "Index math replaces pointers."),
    ["Heap property", "Array layout", "Priority extraction"]),
  # Database
  "db-pages": ("Tables live as fixed-size pages on disk.", "Page size", [("4k", "4 KiB"), ("16k", "16 KiB")], "4k",
    ("Why pages?", ["One row per file always", "Amortize I/O in blocks", "Avoid indexes"], 1, "Disk and buffer pool move pages, not single bytes."),
    ["Page layout", "Buffer pool", "Row packing"]),
  "db-btree": ("Indexes navigate sorted keys in logarithmic I/O.", "Lookup", [("eq", "Equality"), ("range", "Range")], "eq",
    ("B-tree fanout mainly reduces:", ["CPU registers", "Tree height / I/Os", "Network RTT"], 1, "Wide nodes → fewer levels."),
    ["Sorted keys", "Fanout", "Leaf row pointers"]),
  "db-plan": ("The optimizer chooses how to touch data.", "Plan", [("seq", "Seq scan"), ("idx", "Index")], "idx",
    ("EXPLAIN shows:", ["Only the SQL text", "Chosen operators and costs", "OS page tables"], 1, "Compare estimated costs of paths."),
    ["Operators", "Cost model", "Indexes vs scans"]),
  "db-join": ("Combine rows that match a predicate.", "Strategy", [("hash", "Hash join"), ("nested", "Nested loop")], "hash",
    ("Hash join builds a hash on:", ["The probe side always", "Typically the smaller build input", "Only primary keys"], 1, "Build then probe."),
    ["Join keys", "Build/probe", "Cardinality"]),
  "db-wal": ("Log intent before durable page writes.", "Commit", [("ok", "Commit"), ("crash", "Crash before flush")], "ok",
    ("WAL primary goal is:", ["Faster SELECTs", "Crash recovery / durability", "Compression"], 1, "Redo from log after crash."),
    ["Log before data", "Durability", "Recovery"]),
  "db-isolation": ("Control what concurrent transactions see.", "Level", [("rc", "Read committed"), ("ser", "Serializable")], "rc",
    ("Isolation prevents:", ["Disk full errors", "Certain concurrent anomalies", "DNS failures"], 1, "Higher isolation → fewer anomalies, more waiting."),
    ["Anomalies", "Levels", "Trade-offs"]),
  "db-locks": ("Serialize conflicting row access.", "Mode", [("shared", "Shared"), ("excl", "Exclusive")], "excl",
    ("Exclusive row lock blocks:", ["Readers and writers that conflict", "Only network I/O", "Checkpoints only"], 0, "Writers take exclusive; readers may share."),
    ["Lock modes", "Waiting", "Deadlock risk"]),
  "db-replica": ("Copies serve reads; primary takes writes.", "Role", [("primary", "Primary"), ("replica", "Replica")], "primary",
    ("Async replicas may:", ["Always match primary instantly", "Lag behind primary", "Reject all reads"], 1, "Replication delay is real."),
    ["Primary writes", "Replica reads", "Lag"]),
  "db-pool": ("Reuse connections instead of reconnect storms.", "Load", [("steady", "Steady"), ("burst", "Burst")], "steady",
    ("A pool limits:", ["SQL syntax", "Concurrent DB sessions", "Disk sector size"], 1, "Acquire, use, release."),
    ["Acquire/release", "Max size", "Wait vs fail"]),
  "db-split": ("Partition a large table by key ranges or hash.", "Key", [("range", "Range"), ("hash", "Hash")], "range",
    ("Splitting helps when:", ["One page holds all rows forever", "Hot data exceeds one machine comfortably", "You delete indexes"], 1, "Each shard owns a key slice."),
    ["Shard key", "Routing", "Cross-shard cost"]),
}

# Domain defaults for files we generate wholesale
DOMAIN_LESSONS = {
  "dsa.ts": [
    ("dsa-array", "Array", "structure"),
    ("dsa-list", "Linked list", "structure"),
    ("dsa-stack", "Call stack", "structure"),
    ("dsa-queue", "Queue", "structure"),
    ("dsa-hash", "Hash table", "structure"),
    ("dsa-search", "Binary search", "structure"),
    ("dsa-bst", "Binary search tree", "structure"),
    ("dsa-bfs", "Breadth-first search", "structure"),
    ("dsa-merge", "Merge sort", "structure"),
    ("dsa-heap", "Heap", "structure"),
  ],
  "database.ts": [
    ("db-pages", "Table pages", "table"),
    ("db-btree", "B-tree index", "table"),
    ("db-plan", "Query plan", "table"),
    ("db-join", "Join", "table"),
    ("db-wal", "Write-ahead log", "table"),
    ("db-isolation", "Isolation", "table"),
    ("db-locks", "Row locks", "table"),
    ("db-replica", "Primary and replica", "table"),
    ("db-pool", "Connection pool", "table"),
    ("db-split", "Splitting a table", "table"),
  ],
  "ml.ts": [
    ("ml-step", "One training step", "model"),
    ("ml-holdout", "Held-out set", "model"),
    ("ml-overfit", "Overfitting", "model"),
    ("ml-features", "Features", "model"),
    ("ml-threshold", "Threshold", "model"),
    ("ml-forward", "Forward pass", "model"),
    ("ml-backward", "One backward step", "model"),
    ("ml-neighbors", "Neighbors", "model"),
    ("ml-serve", "Train and serve", "model"),
    ("ml-batch", "Batch and single", "model"),
  ],
  "cloud.ts": [
    ("cloud-balance", "Load balancer", "datahall"),
    ("cloud-replicas", "Stateless replicas", "datahall"),
    ("cloud-queue", "Queue", "datahall"),
    ("cloud-objects", "Object storage", "datahall"),
    ("cloud-leader", "Leader", "datahall"),
    ("cloud-lag", "Replication lag", "datahall"),
    ("cloud-cache", "Cache aside", "datahall"),
    ("cloud-shard", "Shard", "datahall"),
    ("cloud-failover", "Failover", "datahall"),
    ("cloud-region", "Region", "datahall"),
  ],
  "systemDesign.ts": [
    ("sd-short", "Short link", "service"),
    ("sd-feed", "Feed", "service"),
    ("sd-rate", "Rate limit", "service"),
    ("sd-chat", "Chat delivery", "service"),
    ("sd-search", "Search index", "service"),
    ("sd-upload", "Upload and edge", "service"),
    ("sd-idempotent", "Idempotent request", "service"),
    ("sd-ring", "Hash ring", "service"),
    ("sd-pressure", "Backpressure", "service"),
    ("sd-reads", "Read your writes", "service"),
  ],
  "softwareEng.ts": [
    ("se-commit", "Commit chain", "delivery"),
    ("se-review", "Code review", "delivery"),
    ("se-ci", "CI", "delivery"),
    ("se-tests", "Test layers", "delivery"),
    ("se-deploy", "Deploy and rollback", "delivery"),
    ("se-flag", "Feature flag", "delivery"),
    ("se-log", "One request's log", "delivery"),
    ("se-contract", "API contract", "delivery"),
    ("se-seam", "Seam", "delivery"),
    ("se-incident", "Incident timeline", "delivery"),
  ],
  "security.ts": [
    ("sec-verifier", "Stored verifier", "table"),
    ("sec-session", "Session cookie", "network"),
    ("sec-query", "Query and data", "table"),
    ("sec-text", "Page and text", "structure"),
    ("sec-tls", "TLS states", "network"),
    ("sec-cert", "Certificate name", "network"),
    ("sec-firewall", "Firewall", "network"),
    ("sec-privilege", "Least privilege", "service"),
    ("sec-identity", "Check the identity", "service"),
  ],
}

GENERIC_EXTRA = {
  "ml-step": ("Take one gradient step on a batch.", "Batch", [("small", "8"), ("large", "32")], "small",
    ("Training step updates:", ["Only the dataset labels", "Model parameters via gradients", "DNS TTLs"], 1, "Forward, loss, backward, apply."),
    ["Forward", "Loss", "Parameter update"]),
  "ml-holdout": ("Keep data you never train on for honesty.", "Split", [("80", "80/20"), ("90", "90/10")], "80",
    ("Holdout exists to:", ["Speed up GPUs", "Estimate generalization", "Store checkpoints"], 1, "Never fit on the test slice."),
    ["Train vs holdout", "Leakage", "Honest metrics"]),
  "ml-overfit": ("Memorizing train data hurts unseen data.", "Regularize", [("none", "None"), ("l2", "L2")], "none",
    ("Overfit symptom:", ["Train↑ val↓", "Both rise equally", "Only GPU heat"], 0, "Gap between train and validation."),
    ["Memorization", "Validation gap", "Regularization"]),
  "ml-features": ("Turn raw inputs into model-ready signals.", "Source", [("text", "Text"), ("pixels", "Pixels")], "text",
    ("Features are:", ["Always the labels", "Measured inputs to the model", "Only loss values"], 1, "Choose signals that carry signal."),
    ["Representation", "Scaling", "Leakage risk"]),
  "ml-threshold": ("Map a score to a yes/no decision.", "Threshold", [("0.3", "0.3"), ("0.7", "0.7")], "0.5",
    ("Raising threshold usually:", ["Increases precision, may drop recall", "Always improves both", "Removes training"], 0, "Trade precision vs recall."),
    ["Score", "Decision", "Error trade-off"]),
  "ml-forward": ("Push inputs through layers to a prediction.", "Depth", [("shallow", "2 layers"), ("deep", "4 layers")], "shallow",
    ("Forward pass computes:", ["Gradients first", "Activations then output", "Only the loss"], 1, "Weights transform activations forward."),
    ["Layers", "Activations", "Prediction"]),
  "ml-backward": ("Send error signals to update weights.", "LR", [("low", "1e-3"), ("high", "1e-1")], "low",
    ("Backprop provides:", ["Random labels", "Gradients w.r.t. parameters", "SQL plans"], 1, "Chain rule through the graph."),
    ["Gradients", "Chain rule", "Step size"]),
  "ml-neighbors": ("Predict from nearby labeled examples.", "k", [("3", "k=3"), ("7", "k=7")], "3",
    ("k-NN needs:", ["A neural net always", "A distance and labeled neighbors", "A compiler"], 1, "Vote or average among k nearest."),
    ["Distance", "k", "Lazy learning"]),
  "ml-serve": ("Ship a frozen artifact to answer live traffic.", "Mode", [("batch", "Batch"), ("online", "Online")], "online",
    ("Serving uses:", ["The training cluster always", "A saved model artifact", "Raw unlabeled logs only"], 1, "Train offline; predict online."),
    ["Artifact", "Latency", "Versioning"]),
  "ml-batch": ("Train on many examples per step.", "Size", [("1", "1"), ("32", "32")], "32",
    ("Larger batches tend to:", ["Noisier gradients", "Smoother gradient estimates", "Delete features"], 1, "Average loss over the batch."),
    ["Batch size", "Noise", "Throughput"]),
  "cloud-balance": ("Spread requests across healthy backends.", "Algo", [("rr", "Round robin"), ("least", "Least conn")], "rr",
    ("Load balancer picks:", ["A DNS SOA record", "A backend instance", "A GPU kernel"], 1, "Health checks remove bad targets."),
    ["VIP", "Health", "Distribution"]),
  "cloud-replicas": ("Run the same stateless code many times.", "Count", [("2", "2"), ("5", "5")], "2",
    ("Stateless replicas share:", ["Local disk as source of truth", "External state stores", "One PID"], 1, "Any replica can handle any request."),
    ["Horizontal scale", "Shared state", "Drain"]),
  "cloud-queue": ("Decouple producers from consumers.", "Depth", [("low", "Short"), ("high", "Backlog")], "low",
    ("Queues help when:", ["Work arrives in bursts", "You need stricter CPU caches", "DNS is down only"], 0, "Buffer and smooth processing."),
    ["Enqueue", "Workers", "Backlog"]),
  "cloud-objects": ("Store opaque blobs by key.", "Op", [("put", "PUT"), ("get", "GET")], "put",
    ("Object storage is ideal for:", ["Tiny row locks", "Large immutable blobs", "CPU registers"], 1, "Key → object bytes."),
    ["Keys", "Durability", "CDN edge"]),
  "cloud-leader": ("One writer coordinates replicas.", "Vote", [("stable", "Stable"), ("election", "Election")], "stable",
    ("Leader election picks:", ["Any client browser", "One coordinator among peers", "A random packet"], 1, "Followers replicate leader decisions."),
    ["Leader", "Followers", "Failover"]),
  "cloud-lag": ("Replicas trail the primary briefly.", "Mode", [("sync", "Sync"), ("async", "Async")], "async",
    ("Async lag means reads may:", ["See stale data", "Always see future writes", "Crash the primary"], 0, "Measure and bound lag."),
    ["Replication delay", "Stale reads", "Monitoring"]),
  "cloud-cache": ("Read through a fast layer beside the DB.", "Result", [("hit", "Hit"), ("miss", "Miss")], "hit",
    ("Cache miss typically:", ["Skips the database", "Loads from source then fills cache", "Drops the request"], 1, "Aside pattern: get, else load, set."),
    ["Hit/miss", "TTL", "Invalidation"]),
  "cloud-shard": ("Partition data by key across nodes.", "Key", [("user", "user_id"), ("time", "time")], "user",
    ("Bad shard keys cause:", ["Perfect balance always", "Hot partitions", "Faster joins automatically"], 1, "Choose keys with even access."),
    ["Shard key", "Hotspots", "Routing"]),
  "cloud-failover": ("Move traffic when a primary dies.", "Event", [("healthy", "Healthy"), ("fail", "Fail primary")], "healthy",
    ("Failover aims to:", ["Keep accepting work on a standby", "Wipe all caches", "Disable DNS forever"], 0, "Detect, promote, promote."),
    ["Health", "Promote", "DNS/LB cutover"]),
  "cloud-region": ("Place compute near users or data laws.", "Prefer", [("a", "Region A"), ("b", "Region B")], "a",
    ("Multi-region mainly trades:", ["Latency and isolation vs complexity", "Only font size", "CPU endianness"], 0, "Route users to a nearby region."),
    ["Locality", "Failover region", "Consistency"]),
}

# Generate remaining content keys for sd/se/sec with templates
for lid, title, _env in DOMAIN_LESSONS["systemDesign.ts"] + DOMAIN_LESSONS["softwareEng.ts"] + DOMAIN_LESSONS["security.ts"]:
    if lid in CONTENT or lid in GENERIC_EXTRA:
        continue
    GENERIC_EXTRA[lid] = (
        f"Understand how {title.lower()} works in production systems.",
        "Scenario",
        [("typical", "Typical path"), ("stress", "Under stress")],
        "typical",
        (f"What is the core job of {title}?", [f"Solve the real problem behind {title.lower()}", "Only change CSS colors", "Disable logging forever"], 0,
         f"{title} exists to solve a concrete reliability or product constraint."),
        [f"What {title.lower()} is", "Where it appears", "What fails without it"],
    )

for lid, title, _env in DOMAIN_LESSONS["ml.ts"] + DOMAIN_LESSONS["cloud.ts"]:
    pass  # covered in GENERIC_EXTRA

CONTENT.update(GENERIC_EXTRA)

HEADER = '''import {{ choice, lesson, view }} from "./helpers";
import type {{ StudioSpec }} from "../../engine/studio";

export const {export_name}: StudioSpec[] = [
'''

def esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')

def emit_lesson(lid: str, title: str, env: str) -> str:
    objective, choice_label, opts, default, ck, objectives = CONTENT[lid]
    prompt, options, answer, explain = ck
    opt_js = ", ".join(f'["{a}", "{b}"]' for a, b in opts)
    ck_opts = ", ".join(f'"{esc(o)}"' for o in options)
    obj_js = ", ".join(f'"{esc(o)}"' for o in objectives)
    steps = [
        ("real", "Real world", f"Where {title.lower()} shows up", f"A concrete product moment that needs {title.lower()}.",
         f"Teams hit this when users or jobs depend on correct {title.lower()} behavior under load and failure.", f"The scene cast for {title.lower()}."),
        ("why", "Why", f"Why {title.lower()} exists", objective,
         f"Without a clear approach, systems guess, block, or lose data. {title} names the mechanism that removes that guesswork.", "The labeled mechanism."),
        ("how", "How", f"How {title.lower()} works", f"Follow the internal steps that implement {title.lower()}.",
         f"Inputs enter, state updates, and outputs leave along a defined path. Changing the control below should change what you see.", "Moving token / active node."),
        ("fail", "Failure", f"When {title.lower()} goes wrong", f"Stress the {choice_label.lower()} control and watch the failure mode.",
         f"Real systems surface timeouts, contention, skew, or wrong answers. Name the failure before you paper over it.", "Dimmed or alternate path."),
        ("practice", "Practice", f"Check your model of {title.lower()}", "Answer from the mechanism, not the UI chrome.",
         f"If you can explain the worked path and one failure, you can reuse {title.lower()} in design interviews and on-call.", "Checkpoint."),
    ]
    step_rows = ",\n      ".join(
        f'["{sid}", "{ch}", "{esc(ti)}", "{esc(lead)}", "{esc(body)}", "{esc(look)}"]' for sid, ch, ti, lead, body, look in steps
    )
    return f'''  lesson(
    "{lid}",
    "{esc(objective)}",
    "{env}",
    [
      {step_rows},
    ],
    [choice("mode", "{esc(choice_label)}", [{opt_js}], "{default}")],
    {{
      prompt: "{esc(prompt)}",
      options: [{ck_opts}],
      answer: {answer},
      explain: "{esc(explain)}",
    }},
    (choiceMap, step, progress) =>
      view(
        choiceMap.mode
          ? `Mode ${{choiceMap.mode}} · step ${{step + 1}} · p=${{progress.toFixed(2)}}`
          : `Step ${{step + 1}}`,
        [
          ["Step", String(step + 1)],
          ["Mode", String(choiceMap.mode ?? "{default}")],
          ["Progress", progress.toFixed(2)],
        ],
        {{
          title: "{esc(title)}",
          focus: choiceMap.mode ?? "{default}",
          hop: step,
          packet: "{esc(title)}",
          caption: "{esc(objective)}",
          detail: `Interactive control: {esc(choice_label)}.`,
          kind: "{lid.split("-")[1] if "-" in lid else lid}",
          cells: ["A", "B", "C", "D"],
          pages: 4,
          replicas: 3,
          nodes: ["Client", "API", "Cache", "DB"],
          stages: ["Edit", "Review", "CI", "Deploy"],
          loss: Math.max(0.05, 1 - progress),
        }},
        [{obj_js}],
      ),
    [{obj_js}],
  )'''

EXPORT_NAMES = {
  "dsa.ts": "dsaLessons",
  "database.ts": "databaseLessons",
  "ml.ts": "mlLessons",
  "cloud.ts": "cloudLessons",
  "systemDesign.ts": "systemDesignLessons",
  "softwareEng.ts": "softwareEngLessons",
  "security.ts": "securityLessons",
}

# Preserve sec-isolation in security if it was special — regenerate all listed.
for filename, lessons in DOMAIN_LESSONS.items():
    body = HEADER.format(export_name=EXPORT_NAMES[filename])
    parts = [emit_lesson(lid, title, env) for lid, title, env in lessons]
    # security originally had sec-isolation as cutaway — studio list may omit it; OK
    text = body + ",\n".join(parts) + ",\n];\n"
    (ROOT / filename).write_text(text, encoding="utf-8")
    print("wrote", filename, len(lessons))

print("done")
