export type Difficulty = "foundational" | "intermediate" | "advanced";
export type Publication = "published" | "planned";

export type LessonRecord = {
  id: string;
  title: string;
  domain: string;
  module: string;
  difficulty: Difficulty;
  minutes: number;
  prerequisites: string[];
  assets: string[];
  simulation: string;
  status: Publication;
};

const published = (
  ...args: Parameters<typeof planned>
): LessonRecord => ({ ...planned(...args), status: "published" });

const planned = (
  id: string,
  title: string,
  domain: string,
  module: string,
  difficulty: Difficulty,
  minutes: number,
  assets: string[],
  simulation: string,
  prerequisites: string[] = [],
): LessonRecord => ({
  id,
  title,
  domain,
  module,
  difficulty,
  minutes,
  prerequisites,
  assets,
  simulation,
  status: "planned",
});

/** Catalog metadata. A lesson is playable only when status is published and a player exists. */
export const LESSONS: LessonRecord[] = [
  {
    id: "os-paging",
    title: "Paging",
    domain: "Operating systems",
    module: "Memory",
    difficulty: "foundational",
    minutes: 15,
    prerequisites: [],
    assets: ["computer-cutaway"],
    simulation: "memory.address",
    status: "published",
  },
  published("os-page-fault", "Page fault", "Operating systems", "Memory", "intermediate", 8, ["computer-cutaway"], "memory.address", ["os-paging"]),
  published("os-tlb", "TLB", "Operating systems", "Memory", "intermediate", 8, ["computer-cutaway"], "memory.address", ["os-paging"]),
  published("os-processes", "Processes", "Operating systems", "Processes", "foundational", 8, ["process-floor"], "schedule.floor"),
  published("os-scheduling", "CPU scheduling", "Operating systems", "Processes", "intermediate", 8, ["process-floor"], "schedule.floor", ["os-processes"]),
  published("os-threads", "Threads", "Operating systems", "Processes", "intermediate", 8, ["process-floor"], "schedule.floor", ["os-processes"]),
  published("os-deadlock", "Deadlock", "Operating systems", "Processes", "advanced", 8, ["process-floor"], "schedule.floor", ["os-mutex"]),
  published("os-mutex", "Mutex", "Operating systems", "Processes", "intermediate", 8, ["process-floor"], "schedule.floor", ["os-threads"]),
  published("os-file-blocks", "File blocks", "Operating systems", "Storage", "intermediate", 8, ["computer-cutaway"], "storage.blocks"),
  published("os-syscall", "System call", "Operating systems", "Kernel", "foundational", 8, ["computer-cutaway"], "cpu.cycle"),

  published("net-packet", "One packet's path", "Computer networks", "Path", "foundational", 8, ["network-path"], "net.path"),
  published("net-ethernet", "Ethernet frame", "Computer networks", "Path", "foundational", 8, ["network-path"], "net.path", ["net-packet"]),
  published("net-ip", "IP and subnet", "Computer networks", "Path", "intermediate", 8, ["network-path"], "net.path", ["net-packet"]),
  published("net-routing", "Routing", "Computer networks", "Path", "intermediate", 8, ["network-path"], "net.path", ["net-ip"]),
  published("net-handshake", "TCP handshake", "Computer networks", "Transport", "intermediate", 8, ["network-path"], "net.tcp", ["net-packet"]),
  published("net-window", "TCP window", "Computer networks", "Transport", "advanced", 8, ["network-path"], "net.tcp", ["net-handshake"]),
  published("net-dns", "DNS", "Computer networks", "Names", "foundational", 8, ["network-path"], "net.path"),
  published("net-http", "HTTP request", "Computer networks", "Names", "foundational", 8, ["network-path"], "net.path", ["net-dns"]),
  published("net-nat", "NAT", "Computer networks", "Path", "intermediate", 8, ["network-path"], "net.path", ["net-ip"]),
  published("net-cdn", "CDN", "Computer networks", "Names", "intermediate", 8, ["network-path", "data-hall"], "net.path", ["net-http"]),

  published("dsa-array", "Array", "Data structures", "Linear", "foundational", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-list", "Linked list", "Data structures", "Linear", "foundational", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-stack", "Call stack", "Data structures", "Linear", "foundational", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-queue", "Queue", "Data structures", "Linear", "foundational", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-hash", "Hash table", "Data structures", "Maps", "intermediate", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-search", "Binary search", "Data structures", "Search", "foundational", 8, ["structure-bench"], "struct.stepper", ["dsa-array"]),
  published("dsa-bst", "Binary search tree", "Data structures", "Search", "intermediate", 8, ["structure-bench"], "struct.stepper", ["dsa-search"]),
  published("dsa-bfs", "Breadth-first search", "Data structures", "Graphs", "intermediate", 8, ["structure-bench"], "struct.stepper", ["dsa-queue"]),
  published("dsa-merge", "Merge sort", "Data structures", "Sorting", "intermediate", 8, ["structure-bench"], "struct.stepper"),
  published("dsa-heap", "Heap", "Data structures", "Search", "advanced", 8, ["structure-bench"], "struct.stepper"),

  published("db-pages", "Table pages", "Database", "Access", "foundational", 8, ["table-hall"], "db.engine"),
  published("db-btree", "B-tree index", "Database", "Access", "intermediate", 10, ["table-hall"], "db.engine", ["db-pages"]),
  published("db-plan", "Query plan", "Database", "Access", "intermediate", 8, ["table-hall"], "db.engine", ["db-pages"]),
  published("db-join", "Join", "Database", "Access", "intermediate", 8, ["table-hall"], "db.engine", ["db-plan"]),
  published("db-wal", "Write-ahead log", "Database", "Transactions", "intermediate", 8, ["table-hall"], "db.log", ["db-pages"]),
  published("db-isolation", "Isolation", "Database", "Transactions", "advanced", 8, ["table-hall"], "db.log", ["db-wal"]),
  published("db-locks", "Row locks", "Database", "Transactions", "intermediate", 8, ["table-hall"], "db.log"),
  published("db-replica", "Primary and replica", "Database", "Transactions", "advanced", 8, ["table-hall"], "db.log", ["db-wal"]),
  published("db-pool", "Connection pool", "Database", "Access", "foundational", 8, ["table-hall"], "db.engine"),
  published("db-split", "Splitting a table", "Database", "Access", "intermediate", 8, ["table-hall"], "db.engine", ["db-pages"]),

  published("arch-cycle", "Fetch, decode, execute", "Computer architecture", "Processor", "foundational", 8, ["computer-cutaway"], "cpu.cycle"),
  published("arch-alu", "Registers and ALU", "Computer architecture", "Processor", "foundational", 8, ["computer-cutaway"], "cpu.cycle", ["arch-cycle"]),
  published("arch-cache", "Cache hit and miss", "Computer architecture", "Memory", "intermediate", 8, ["computer-cutaway"], "memory.hierarchy"),
  published("arch-pipeline", "CPU pipeline", "Computer architecture", "Processor", "advanced", 10, ["computer-cutaway"], "cpu.cycle", ["arch-cycle"]),
  published("arch-branch", "Branch prediction", "Computer architecture", "Processor", "advanced", 8, ["computer-cutaway"], "cpu.cycle", ["arch-pipeline"]),
  published("arch-cores", "Two cores", "Computer architecture", "Memory", "advanced", 8, ["computer-cutaway"], "cores.pair", ["arch-cache"]),
  published("arch-interrupt", "Interrupt", "Computer architecture", "Processor", "intermediate", 8, ["computer-cutaway"], "cpu.cycle", ["arch-cycle"]),
  published("arch-dma", "DMA", "Computer architecture", "Memory", "intermediate", 8, ["computer-cutaway"], "storage.blocks"),
  published("arch-hierarchy", "Memory hierarchy", "Computer architecture", "Memory", "foundational", 8, ["computer-cutaway"], "memory.hierarchy"),
  published("arch-ssd", "SSD versus RAM", "Computer architecture", "Memory", "intermediate", 8, ["computer-cutaway"], "storage.blocks", ["os-paging"]),

  published("sec-isolation", "Process isolation", "Cybersecurity", "Boundaries", "foundational", 8, ["process-floor"], "trust.boundary", ["os-processes"]),
  published("sec-verifier", "Stored verifier", "Cybersecurity", "Boundaries", "intermediate", 8, ["table-hall"], "trust.boundary"),
  published("sec-session", "Session cookie", "Cybersecurity", "Boundaries", "intermediate", 8, ["network-path"], "net.path"),
  published("sec-query", "Query and data", "Cybersecurity", "Boundaries", "intermediate", 8, ["table-hall"], "trust.boundary"),
  published("sec-text", "Page and text", "Cybersecurity", "Boundaries", "intermediate", 8, ["computer-cutaway"], "trust.boundary"),
  published("sec-tls", "TLS states", "Cybersecurity", "Boundaries", "advanced", 10, ["network-path"], "net.tls", ["net-handshake"]),
  published("sec-cert", "Certificate name", "Cybersecurity", "Boundaries", "intermediate", 8, ["network-path"], "net.tls", ["sec-tls"]),
  published("sec-firewall", "Firewall", "Cybersecurity", "Boundaries", "foundational", 8, ["network-path"], "net.path", ["net-packet"]),
  published("sec-privilege", "Least privilege", "Cybersecurity", "Boundaries", "foundational", 8, ["service-town"], "trust.boundary"),
  published("sec-identity", "Check the identity", "Cybersecurity", "Boundaries", "intermediate", 8, ["computer-cutaway"], "trust.boundary"),

  published("ml-step", "One training step", "Machine learning", "Models", "foundational", 8, ["model-lab"], "learn.loop"),
  published("ml-holdout", "Held-out set", "Machine learning", "Models", "foundational", 8, ["model-lab"], "learn.loop", ["ml-step"]),
  published("ml-overfit", "Overfitting", "Machine learning", "Models", "intermediate", 8, ["model-lab"], "learn.loop", ["ml-holdout"]),
  published("ml-features", "Features", "Machine learning", "Models", "foundational", 8, ["model-lab"], "learn.loop"),
  published("ml-threshold", "Threshold", "Machine learning", "Models", "foundational", 8, ["model-lab"], "learn.loop"),
  published("ml-forward", "Forward pass", "Machine learning", "Models", "intermediate", 8, ["model-lab"], "learn.loop", ["ml-features"]),
  published("ml-backward", "One backward step", "Machine learning", "Models", "advanced", 10, ["model-lab"], "learn.loop", ["ml-forward"]),
  published("ml-neighbors", "Neighbors", "Machine learning", "Models", "intermediate", 8, ["model-lab"], "learn.loop"),
  published("ml-serve", "Train and serve", "Machine learning", "Models", "intermediate", 8, ["model-lab"], "learn.loop", ["ml-step"]),
  published("ml-batch", "Batch and single", "Machine learning", "Models", "intermediate", 8, ["model-lab"], "learn.loop", ["ml-step"]),

  published("cloud-balance", "Load balancer", "Cloud", "Operations", "foundational", 8, ["data-hall"], "cluster.ops"),
  published("cloud-replicas", "Stateless replicas", "Cloud", "Operations", "intermediate", 8, ["data-hall"], "cluster.ops", ["cloud-balance"]),
  published("cloud-queue", "Queue", "Cloud", "Operations", "foundational", 8, ["data-hall"], "cluster.ops"),
  published("cloud-objects", "Object storage", "Cloud", "Operations", "foundational", 8, ["data-hall"], "cluster.ops"),
  published("cloud-leader", "Leader", "Cloud", "Operations", "advanced", 8, ["data-hall"], "cluster.ops"),
  published("cloud-lag", "Replication lag", "Cloud", "Operations", "intermediate", 8, ["data-hall"], "cluster.ops", ["cloud-leader"]),
  published("cloud-cache", "Cache aside", "Cloud", "Operations", "intermediate", 8, ["data-hall"], "cluster.ops"),
  published("cloud-shard", "Shard", "Cloud", "Operations", "intermediate", 8, ["data-hall"], "cluster.ops"),
  published("cloud-failover", "Failover", "Cloud", "Operations", "intermediate", 8, ["data-hall"], "cluster.ops", ["cloud-balance"]),
  published("cloud-region", "Region", "Cloud", "Operations", "advanced", 8, ["data-hall"], "cluster.ops", ["cloud-failover"]),

  published("sd-short", "Short link", "System design", "Services", "foundational", 8, ["service-town"], "design.flow"),
  published("sd-feed", "Feed", "System design", "Services", "intermediate", 8, ["service-town"], "design.flow"),
  published("sd-rate", "Rate limit", "System design", "Services", "foundational", 8, ["service-town"], "design.flow"),
  published("sd-chat", "Chat delivery", "System design", "Services", "intermediate", 8, ["service-town"], "design.flow"),
  published("sd-search", "Search index", "System design", "Services", "intermediate", 8, ["service-town"], "design.flow"),
  published("sd-upload", "Upload and edge", "System design", "Services", "intermediate", 8, ["service-town", "data-hall"], "design.flow"),
  published("sd-idempotent", "Idempotent request", "System design", "Services", "intermediate", 8, ["service-town"], "design.flow"),
  published("sd-ring", "Hash ring", "System design", "Services", "advanced", 8, ["service-town"], "design.flow", ["dsa-hash"]),
  published("sd-pressure", "Backpressure", "System design", "Services", "advanced", 8, ["service-town"], "design.flow", ["cloud-queue"]),
  published("sd-reads", "Read your writes", "System design", "Services", "advanced", 8, ["service-town"], "design.flow", ["cloud-lag"]),

  published("se-commit", "Commit chain", "Software engineering", "Delivery", "foundational", 8, ["delivery-line"], "delivery.line"),
  published("se-review", "Code review", "Software engineering", "Delivery", "foundational", 8, ["delivery-line"], "delivery.line", ["se-commit"]),
  published("se-ci", "CI", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line", ["se-commit"]),
  published("se-tests", "Test layers", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line"),
  published("se-deploy", "Deploy and rollback", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line", ["se-ci"]),
  published("se-flag", "Feature flag", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line"),
  published("se-log", "One request's log", "Software engineering", "Delivery", "foundational", 8, ["delivery-line"], "delivery.line"),
  published("se-contract", "API contract", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line"),
  published("se-seam", "Seam", "Software engineering", "Delivery", "advanced", 8, ["delivery-line"], "delivery.line"),
  published("se-incident", "Incident timeline", "Software engineering", "Delivery", "intermediate", 8, ["delivery-line"], "delivery.line"),
];

export function publishedLessons(): LessonRecord[] {
  return LESSONS.filter((lesson) => lesson.status === "published");
}

export function lessonById(id: string): LessonRecord | undefined {
  return LESSONS.find((lesson) => lesson.id === id);
}

export function domains(): string[] {
  return [...new Set(LESSONS.map((lesson) => lesson.domain))];
}

export function lessonsIn(domain: string, module?: string): LessonRecord[] {
  return LESSONS.filter(
    (lesson) => lesson.domain === domain && (module == null || lesson.module === module),
  );
}

export function neighborLessons(id: string): { previous: LessonRecord | null; next: LessonRecord | null } {
  const published = publishedLessons();
  const index = published.findIndex((lesson) => lesson.id === id);
  if (index < 0) return { previous: null, next: null };
  return {
    previous: index > 0 ? published[index - 1] : null,
    next: index < published.length - 1 ? published[index + 1] : null,
  };
}

