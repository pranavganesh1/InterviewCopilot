from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / "src/features/conceptStudio/story/scenes"
HEADER = '''import { camera, ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

'''

def S(title, entities, links=None, tokens=None, hud_items=None, legend_items=None, cam=None):
    links = links or []
    tokens = tokens or []
    hud_items = hud_items or []
    legend_items = legend_items or []
    cam = cam or "frameAround([[0,0],[6,0]], 130)"
    return f'''scene({{
    title: "{title}",
    camera: {cam},
    entities: [
{chr(10).join("      " + e + "," for e in entities)}
    ],
    links: [{", ".join(links)}],
    tokens: [{", ".join(tokens)}],
    hud: hud([{ ", ".join(hud_items) }]),
    legend: legend([{ ", ".join(legend_items) }]),
  }})'''

def fn(name, body):
    return f'''export function {name}({{ step, progress, choice }}: Ctx): SceneGraph {{
  void choice;
  return {body};
}}

'''

def domain_file(filename, export_name, lessons, builder):
    parts = []
    mapping = []
    for lid, title in lessons:
        fname = "scene_" + lid.replace("-", "_")
        parts.append(fn(fname, builder(lid, title)))
        mapping.append(f'  "{lid}": {fname},')
    body = "".join(parts) + f"\nexport const {export_name}: Record<string, (ctx: Ctx) => SceneGraph> = {{\n" + "\n".join(mapping) + "\n};\n"
    (ROOT / filename).write_text(HEADER + body, encoding="utf-8")
    print(filename)

def sec(lid, title):
    m = {
        "sec-isolation": S(title, [
            'ent("p1", "processRoom", 0, 0, { label: "proc A", hot: true })',
            'ent("p2", "processRoom", 4, 0, { label: "proc B", hot: true })',
            'ent("kern", "tower", 2, 2, { label: "kernel wall", open: 1, hot: true })',
        ], ['link("a", "p1", "kern", "muted")', 'link("b", "p2", "kern", "muted")'], [],
           ['["iso", "Isolation", "enforced", true]']),
        "sec-verifier": S(title, [
            'ent("user", "phone", 0, 0, { label: "password", hot: true })',
            'ent("hash", "pipelineStage", 3, 0, { label: "hash", hot: true })',
            'ent("store", "dbCylinder", 6, 0, { label: "verifier", hot: progress > 0.5 })',
        ], ['link("a", "user", "hash")', 'link("b", "hash", "store")'], ['token("t", "a", progress, "key", true)']),
        "sec-session": S(title, [
            'ent("b", "browser", 0, 0, { label: "browser", variant: "cookie", hot: true })',
            'ent("srv", "serverRack", 5, 0, { label: "session store", open: 1 })',
        ], ['link("a", "b", "srv")'], ['token("t", "a", progress, "key", true)'],
           ['["sid", "Session", "abc…", true]']),
        "sec-query": S(title, [
            'ent("form", "monitor", 0, 0, { label: "input", variant: "user id", hot: true })',
            'ent("guard", "pipelineStage", 3, 0, { label: "bind params", hot: true })',
            'ent("db", "dbCylinder", 6, 0, { label: "SQL engine" })',
        ], ['link("a", "form", "guard")', 'link("b", "guard", "db")'], ['token("t", "b", progress, "query", true)']),
        "sec-text": S(title, [
            'ent("page", "browser", 0, 0, { label: "page", variant: "HTML", hot: true })',
            'ent("esc", "pipelineStage", 3.5, 0, { label: "escape", hot: true })',
            'ent("dom", "monitor", 6.5, 0, { label: "safe DOM", variant: "text node" })',
        ], ['link("a", "page", "esc")', 'link("b", "esc", "dom")'], ['token("t", "a", progress, "packet")']),
        "sec-tls": S(title, [
            'ent("c", "laptop", 0, 0, { label: "client", open: 1, hot: true })',
            'ent("pad", "pipelineStage", 3, 0, { label: "TLS", hot: true })',
            'ent("s", "serverRack", 6, 0, { label: "server", open: 1 })',
        ], ['link("a", "c", "pad")', 'link("b", "pad", "s")'], ['token("t", "a", progress, "key", true)'],
           ['["tls", "State", step < 2 ? "handshake" : "app data", true]'],
           ['["key", "key", "secrets"]']),
        "sec-cert": S(title, [
            'ent("site", "browser", 0, 0, { label: "example.com", hot: true })',
            'ent("cert", "pageCard", 3, 0, { label: "certificate", hot: true })',
            'ent("ca", "office", 6, 0, { label: "CA", scale: 0.8 })',
        ], ['link("a", "site", "cert")', 'link("b", "cert", "ca", "dashed")'], ['token("t", "a", progress, "key")']),
        "sec-firewall": S(title, [
            'ent("inet", "cloudNode", 0, 0, { label: "internet" })',
            'ent("fw", "pipelineStage", 3, 0, { label: "firewall", hot: true })',
            'ent("lan", "switch", 6, 0, { label: "private LAN", hot: progress > 0.5 })',
        ], ['link("a", "inet", "fw")', 'link("b", "fw", "lan", progress > 0.4 ? "solid" : "muted")'],
           ['token("t", "a", progress, "packet", true)'], ['["rule", "Rule", "allow 443", true]']),
        "sec-privilege": S(title, [
            'ent("admin", "developer", 0, -0.5, { label: "admin", dim: true })',
            'ent("svc", "developer", 0, 1.5, { label: "service acct", hot: true })',
            'ent("api", "serverRack", 4, 0.5, { label: "API", open: 1 })',
        ], ['link("a", "svc", "api", "solid", true)', 'link("b", "admin", "api", "muted")'],
           ['token("t", "a", progress, "key", true)']),
        "sec-identity": S(title, [
            'ent("user", "phone", 0, 0, { label: "claim", hot: true })',
            'ent("idp", "office", 3.5, 0, { label: "IdP", hot: true, scale: 0.85 })',
            'ent("app", "serverRack", 7, 0, { label: "app" })',
        ], ['link("a", "user", "idp")', 'link("b", "idp", "app")'], ['token("t", "a", progress, "key", true)']),
    }
    return m[lid]

domain_file("security.ts", "SEC_SCENES", [
    ("sec-isolation", "Process isolation"),
    ("sec-verifier", "Stored verifier"),
    ("sec-session", "Session cookie"),
    ("sec-query", "Query and data"),
    ("sec-text", "Page and text"),
    ("sec-tls", "TLS states"),
    ("sec-cert", "Certificate name"),
    ("sec-firewall", "Firewall"),
    ("sec-privilege", "Least privilege"),
    ("sec-identity", "Check the identity"),
], sec)

def ml(lid, title):
    def layer(prefix, x, labels, hot_i):
        return [f'ent("{prefix}{i}", "neuralNode", {x}, {i*1.2-1.2}, {{ label: "{lab}", hot: {hot_i} === {i} }})' for i, lab in enumerate(labels)]
    m = {
        "ml-step": S(title, [
            'ent("x", "arrayCells", 0, 0, { label: "batch", variant: "x1|x2|x3", open: 1, hot: true })',
            'ent("m", "pipelineStage", 3, 0, { label: "model", hot: true })',
            'ent("loss", "pipelineStage", 6, 0, { label: "loss", hot: progress > 0.5 })',
        ], ['link("a", "x", "m")', 'link("b", "m", "loss")'], ['token("t", "a", progress, "bit", true)'],
           ['["loss", "Loss", (1 - progress).toFixed(2), true]']),
        "ml-holdout": S(title, [
            'ent("train", "arrayCells", 0, -0.8, { label: "train", variant: "80%", hot: true })',
            'ent("test", "arrayCells", 0, 1, { label: "holdout", variant: "20%", hot: progress > 0.4 })',
            'ent("model", "pipelineStage", 4, 0, { label: "fit", hot: true })',
        ], ['link("a", "train", "model")', 'link("b", "test", "model", "dashed")'], ['token("t", "a", progress, "bit")']),
        "ml-overfit": S(title, [
            'ent("train", "pipelineStage", 0, 0, { label: "train acc ↑", hot: true })',
            'ent("val", "pipelineStage", 4, 0, { label: "val acc ↓", hot: progress > 0.5 })',
            'ent("model", "neuralNode", 2, 1.8, { label: "overfit", hot: true })',
        ], ['link("a", "train", "model")', 'link("b", "val", "model", "dashed")'], []),
        "ml-features": S(title, [
            'ent("raw", "monitor", 0, 0, { label: "raw", variant: "pixels|text", hot: true })',
            'ent("feat", "arrayCells", 4, 0, { label: "features", variant: "f1|f2|f3|f4", open: Math.floor(progress*3), hot: true })',
        ], ['link("a", "raw", "feat")'], ['token("t", "a", progress, "bit", true)']),
        "ml-threshold": S(title, [
            'ent("score", "pipelineStage", 0, 0, { label: "score 0.73", hot: true })',
            'ent("thr", "pipelineStage", 3.5, 0, { label: "threshold", hot: true })',
            'ent("yes", "pipelineStage", 6.5, -1, { label: "positive", hot: progress > 0.5 })',
            'ent("no", "pipelineStage", 6.5, 1, { label: "negative", dim: progress > 0.5 })',
        ], ['link("a", "score", "thr")', 'link("b", "thr", "yes")', 'link("c", "thr", "no", "muted")'],
           ['token("t", "b", progress, "bit", true)']),
        "ml-forward": S(title,
            layer("i", 0, ["x1","x2","x3"], 0) + layer("h", 3, ["h1","h2","h3"], 1) + layer("o", 6, ["y"], 0) +
            ['ent("lab", "pipelineStage", 6, 2, { label: "softmax", hot: true })'],
            ['link("a", "i0", "h0")', 'link("b", "i1", "h1")', 'link("c", "i2", "h2")', 'link("d", "h1", "o0")', 'link("e", "o0", "lab")'],
            ['token("t", "d", progress, "bit", true)'], None, None, 'frameAround([[0,-1.2],[6,2]], 120)'),
        "ml-backward": S(title,
            layer("o", 0, ["loss"], 0) + layer("h", 3, ["h1","h2"], 0) + layer("w", 6, ["w", "b"], 0),
            ['link("a", "o0", "h0")', 'link("b", "o0", "h1")', 'link("c", "h0", "w0")', 'link("d", "h1", "w1")'],
            ['token("t", "a", progress, "bit", true)'], ['["grad", "Gradients", "updating", true]']),
        "ml-neighbors": S(title, [
            'ent("q", "treeNode", 3, 0, { label: "query", hot: true })',
            'ent("n1", "treeNode", 1, -1.5, { label: "n1", hot: progress > 0.3 })',
            'ent("n2", "treeNode", 5, -1.2, { label: "n2", hot: progress > 0.3 })',
            'ent("n3", "treeNode", 4, 1.5, { label: "n3", hot: progress > 0.3 })',
        ], ['link("a", "q", "n1", "dashed")', 'link("b", "q", "n2", "dashed")', 'link("c", "q", "n3", "dashed")'],
           ['token("t", "a", progress, "query")']),
        "ml-serve": S(title, [
            'ent("train", "laptop", 0, 0, { label: "train", open: 1, hot: step < 2 })',
            'ent("art", "pageCard", 3, 0, { label: "artifact", hot: step >= 1 })',
            'ent("api", "serverRack", 6, 0, { label: "serving", open: 2, hot: step >= 2 })',
        ], ['link("a", "train", "art")', 'link("b", "art", "api")'], ['token("t", step < 2 ? "a" : "b", progress, "packet", true)']),
        "ml-batch": S(title, [
            'ent("batch", "arrayCells", 0, 0, { label: "batch 32", variant: "…", hot: true })',
            'ent("single", "pipelineStage", 4, -1, { label: "one example", hot: progress > 0.5 })',
            'ent("gpu", "motherboard", 4, 1.2, { label: "train step", scale: 0.55, hot: true })',
        ], ['link("a", "batch", "gpu")', 'link("b", "single", "gpu", "dashed")'], ['token("t", "a", progress, "bit", true)']),
    }
    return m[lid]

domain_file("ml.ts", "ML_SCENES", [
    ("ml-step", "One training step"),
    ("ml-holdout", "Held-out set"),
    ("ml-overfit", "Overfitting"),
    ("ml-features", "Features"),
    ("ml-threshold", "Threshold"),
    ("ml-forward", "Forward pass"),
    ("ml-backward", "One backward step"),
    ("ml-neighbors", "Neighbors"),
    ("ml-serve", "Train and serve"),
    ("ml-batch", "Batch and single"),
], ml)

def cloud(lid, title):
    m = {
        "cloud-balance": S(title, [
            'ent("u1", "phone", -1, -1, { label: "user", hot: true })',
            'ent("u2", "phone", -1, 1, { label: "user" })',
            'ent("lb", "loadBalancer", 2.5, 0, { label: "load balancer", hot: true })',
            'ent("r1", "serverRack", 6, -1.5, { label: "replica 1", open: progress < 0.34 ? 2 : 1, hot: progress < 0.34 })',
            'ent("r2", "serverRack", 6, 0, { label: "replica 2", open: progress >= 0.34 && progress < 0.67 ? 2 : 1, hot: progress >= 0.34 && progress < 0.67 })',
            'ent("r3", "serverRack", 6, 1.5, { label: "replica 3", open: progress >= 0.67 ? 2 : 1, hot: progress >= 0.67 })',
        ], ['link("a", "u1", "lb")', 'link("b", "u2", "lb")', 'link("c", "lb", "r1")', 'link("d", "lb", "r2")', 'link("e", "lb", "r3")'],
           ['token("t", progress < 0.34 ? "c" : progress < 0.67 ? "d" : "e", progress, "request", true)'],
           ['["target", "Routed to", progress < 0.34 ? "r1" : progress < 0.67 ? "r2" : "r3", true]'],
           ['["req", "request", "shopper request"]'],
           'frameAround([[-1,-1.5],[6,1.5]], 140)'),
        "cloud-replicas": S(title, [
            'ent("lb", "loadBalancer", 0, 0, { label: "LB", hot: true })',
            'ent("r1", "serverRack", 4, -1.2, { label: "stateless A", open: 2, hot: true })',
            'ent("r2", "serverRack", 4, 1.2, { label: "stateless B", open: 2, hot: progress > 0.4 })',
            'ent("db", "dbCylinder", 7.5, 0, { label: "shared state" })',
        ], ['link("a", "lb", "r1")', 'link("b", "lb", "r2")', 'link("c", "r1", "db", "dashed")', 'link("d", "r2", "db", "dashed")'],
           ['token("t", "a", progress, "request", true)']),
        "cloud-queue": S(title, [
            'ent("prod", "office", 0, 0, { label: "producer", scale: 0.8, hot: true })',
            'ent("q", "arrayCells", 3.5, 0, { label: "queue", variant: "j1|j2|j3|j4", open: Math.floor(progress*3), hot: true })',
            'ent("worker", "serverRack", 7, 0, { label: "worker", open: 1 })',
        ], ['link("a", "prod", "q")', 'link("b", "q", "worker")'], ['token("t", "b", progress, "packet", true)']),
        "cloud-objects": S(title, [
            'ent("app", "laptop", 0, 0, { label: "upload", open: 1, hot: true })',
            'ent("obj", "cloudNode", 3.5, 0, { label: "object store", hot: true })',
            'ent("cdn", "serverRack", 7, 0, { label: "edge read", open: 1 })',
        ], ['link("a", "app", "obj")', 'link("b", "obj", "cdn", "dashed")'], ['token("t", "a", progress, "packet", true)']),
        "cloud-leader": S(title, [
            'ent("l", "serverRack", 3, -1.2, { label: "leader", open: 3, hot: true })',
            'ent("f1", "serverRack", 0, 1, { label: "follower", open: 1 })',
            'ent("f2", "serverRack", 6, 1, { label: "follower", open: 1 })',
        ], ['link("a", "l", "f1")', 'link("b", "l", "f2")'], ['token("t", "a", progress, "packet", true)']),
        "cloud-lag": S(title, [
            'ent("pri", "dbCylinder", 0, 0, { label: "primary", hot: true })',
            'ent("rep", "dbCylinder", 5, 0, { label: "replica", hot: progress > 0.5 })',
            'ent("lag", "pipelineStage", 2.5, 1.5, { label: "lag ms", hot: true })',
        ], ['link("a", "pri", "rep", "dashed")', 'link("b", "pri", "lag", "muted")'],
           ['token("t", "a", Math.max(0, progress - 0.2), "packet", true)'],
           ['["lag", "Lag", `${Math.round((1-progress)*120)} ms`, true]']),
        "cloud-cache": S(title, [
            'ent("app", "phone", 0, 0, { label: "client", hot: true })',
            'ent("cache", "pipelineStage", 3, 0, { label: "cache", hot: progress < 0.5 })',
            'ent("db", "dbCylinder", 6, 0, { label: "DB", dim: progress < 0.5 })',
        ], ['link("a", "app", "cache")', 'link("b", "cache", "db", progress > 0.5 ? "solid" : "muted")'],
           ['token("t", progress < 0.5 ? "a" : "b", progress, "request", true)'],
           ['["hit", "Cache", progress < 0.5 ? "HIT" : "MISS", progress < 0.5]']),
        "cloud-shard": S(title, [
            'ent("key", "pipelineStage", 0, 0, { label: "shard key", hot: true })',
            'ent("s0", "serverRack", 4, -1.5, { label: "shard 0", open: 1, hot: progress < 0.33 })',
            'ent("s1", "serverRack", 4, 0, { label: "shard 1", open: 1, hot: progress >= 0.33 && progress < 0.66 })',
            'ent("s2", "serverRack", 4, 1.5, { label: "shard 2", open: 1, hot: progress >= 0.66 })',
        ], ['link("a", "key", "s0")', 'link("b", "key", "s1")', 'link("c", "key", "s2")'],
           ['token("t", progress < 0.33 ? "a" : progress < 0.66 ? "b" : "c", progress, "packet", true)']),
        "cloud-failover": S(title, [
            'ent("lb", "loadBalancer", 0, 0, { label: "LB", hot: true })',
            'ent("a", "serverRack", 4, -1, { label: "primary", open: progress < 0.5 ? 2 : 0, hot: progress < 0.5, dim: progress >= 0.5 })',
            'ent("b", "serverRack", 4, 1, { label: "standby", open: progress >= 0.5 ? 2 : 1, hot: progress >= 0.5 })',
        ], ['link("a", "lb", "a", progress < 0.5 ? "solid" : "muted")', 'link("b", "lb", "b", progress >= 0.5 ? "solid" : "dashed")'],
           ['token("t", progress < 0.5 ? "a" : "b", progress, "request", true)'],
           ['["active", "Active", progress < 0.5 ? "primary" : "standby", true]']),
        "cloud-region": S(title, [
            'ent("u", "phone", 0, 0, { label: "user", hot: true })',
            'ent("r1", "cloudNode", 3.5, -1, { label: "region A", hot: true })',
            'ent("r2", "cloudNode", 3.5, 1, { label: "region B", hot: progress > 0.5 })',
            'ent("dns", "resolver", 6.5, 0, { label: "geo DNS", variant: "A/B" })',
        ], ['link("a", "u", "dns")', 'link("b", "dns", "r1")', 'link("c", "dns", "r2", "dashed")'],
           ['token("t", "b", progress, "request", true)']),
    }
    return m[lid]

domain_file("cloud.ts", "CLOUD_SCENES", [
    ("cloud-balance", "Load balancer"),
    ("cloud-replicas", "Stateless replicas"),
    ("cloud-queue", "Queue"),
    ("cloud-objects", "Object storage"),
    ("cloud-leader", "Leader"),
    ("cloud-lag", "Replication lag"),
    ("cloud-cache", "Cache aside"),
    ("cloud-shard", "Shard"),
    ("cloud-failover", "Failover"),
    ("cloud-region", "Region"),
], cloud)

def sd(lid, title):
    m = {
        "sd-short": S(title, [
            'ent("u", "phone", 0, 0, { label: "share link", hot: true })',
            'ent("api", "serverRack", 3.5, 0, { label: "shortener", open: 1, hot: true })',
            'ent("db", "dbCylinder", 7, 0, { label: "map" })',
        ], ['link("a", "u", "api")', 'link("b", "api", "db")'], ['token("t", "a", progress, "request", true)']),
        "sd-feed": S(title, [
            'ent("u", "phone", 0, 0, { label: "home feed", hot: true })',
            'ent("fan", "pipelineStage", 3, 0, { label: "fanout", hot: true })',
            'ent("c", "serverRack", 6, -1, { label: "cache", open: 1 })',
            'ent("db", "dbCylinder", 6, 1, { label: "posts" })',
        ], ['link("a", "u", "fan")', 'link("b", "fan", "c")', 'link("c", "fan", "db", "dashed")'],
           ['token("t", "b", progress, "request", true)']),
        "sd-rate": S(title, [
            'ent("u", "phone", 0, 0, { label: "client", hot: true })',
            'ent("lim", "pipelineStage", 3, 0, { label: "rate limit", hot: true })',
            'ent("api", "serverRack", 6, 0, { label: "API", open: progress < 0.7 ? 1 : 0, dim: progress > 0.7 })',
        ], ['link("a", "u", "lim")', 'link("b", "lim", "api", progress < 0.7 ? "solid" : "muted")'],
           ['token("t", "a", progress, "request", true)'], ['["allow", "Allowed", progress < 0.7 ? "yes" : "429", progress < 0.7]']),
        "sd-chat": S(title, [
            'ent("a", "phone", 0, 0, { label: "Alice", hot: true })',
            'ent("gw", "serverRack", 3.5, 0, { label: "gateway", open: 1 })',
            'ent("b", "phone", 7, 0, { label: "Bob", hot: progress > 0.5 })',
        ], ['link("a", "a", "gw")', 'link("b", "gw", "b")'], ['token("t", "a", progress, "letter", true)'],
           None, ['["letter", "letter", "chat message"]']),
        "sd-search": S(title, [
            'ent("q", "browser", 0, 0, { label: "search", variant: "q=shoes", hot: true })',
            'ent("idx", "arrayCells", 3.5, 0, { label: "index", variant: "inv|posting", open: 1, hot: true })',
            'ent("doc", "dbCylinder", 7, 0, { label: "docs" })',
        ], ['link("a", "q", "idx")', 'link("b", "idx", "doc")'], ['token("t", "a", progress, "query", true)']),
        "sd-upload": S(title, [
            'ent("u", "laptop", 0, 0, { label: "upload", open: 1, hot: true })',
            'ent("edge", "cloudNode", 3.5, 0, { label: "edge", hot: true })',
            'ent("obj", "serverRack", 7, 0, { label: "object store", open: 1 })',
        ], ['link("a", "u", "edge")', 'link("b", "edge", "obj")'], ['token("t", "b", progress, "packet", true)']),
        "sd-idempotent": S(title, [
            'ent("c", "phone", 0, 0, { label: "retry", hot: true })',
            'ent("api", "pipelineStage", 3.5, 0, { label: "idempotency key", hot: true })',
            'ent("db", "dbCylinder", 7, 0, { label: "once" })',
        ], ['link("a", "c", "api")', 'link("b", "api", "db")'],
           ['token("t", "a", progress, "request", true)', 'token("u", "a", Math.max(0, progress-0.2), "request")']),
        "sd-ring": S(title, [
            'ent("k", "pipelineStage", 3, 0, { label: "key", hot: true })',
            'ent("n0", "serverRack", 0, -1, { label: "N0", open: 1, hot: progress < 0.33 })',
            'ent("n1", "serverRack", 6, -1, { label: "N1", open: 1, hot: progress >= 0.33 && progress < 0.66 })',
            'ent("n2", "serverRack", 3, 2, { label: "N2", open: 1, hot: progress >= 0.66 })',
        ], ['link("a", "k", "n0")', 'link("b", "k", "n1")', 'link("c", "k", "n2")'],
           ['token("t", progress < 0.33 ? "a" : progress < 0.66 ? "b" : "c", progress, "packet", true)']),
        "sd-pressure": S(title, [
            'ent("prod", "office", 0, 0, { label: "producer", scale: 0.8, hot: true })',
            'ent("q", "arrayCells", 3.5, 0, { label: "buffer", variant: "||||", open: Math.min(3, Math.floor(progress*4)), hot: true })',
            'ent("cons", "serverRack", 7, 0, { label: "consumer", open: 1, dim: progress > 0.8 })',
        ], ['link("a", "prod", "q")', 'link("b", "q", "cons", progress < 0.8 ? "solid" : "muted")'],
           ['token("t", "a", progress, "packet", true)'], ['["bp", "Backpressure", progress > 0.8 ? "ON" : "off", progress > 0.8]']),
        "sd-reads": S(title, [
            'ent("w", "laptop", 0, -0.8, { label: "write", open: 1, hot: true })',
            'ent("pri", "dbCylinder", 3.5, -0.8, { label: "primary" })',
            'ent("rep", "dbCylinder", 3.5, 1.2, { label: "replica", hot: progress > 0.6 })',
            'ent("r", "phone", 7, 0.2, { label: "read", hot: true })',
        ], ['link("a", "w", "pri")', 'link("b", "pri", "rep", "dashed")', 'link("c", "r", "rep")'],
           ['token("t", "a", progress, "packet", true)']),
    }
    return m[lid]

domain_file("systemDesign.ts", "SD_SCENES", [
    ("sd-short", "Short link"),
    ("sd-feed", "Feed"),
    ("sd-rate", "Rate limit"),
    ("sd-chat", "Chat delivery"),
    ("sd-search", "Search index"),
    ("sd-upload", "Upload and edge"),
    ("sd-idempotent", "Idempotent request"),
    ("sd-ring", "Hash ring"),
    ("sd-pressure", "Backpressure"),
    ("sd-reads", "Read your writes"),
], sd)

def se(lid, title):
    stages = ["Edit", "Review", "CI", "Test", "Deploy", "Prod"]
    m = {
        "se-commit": S(title, [
            'ent("dev", "developer", 0, 0, { label: "author", hot: true })',
            'ent("repo", "monitor", 3.5, 0, { label: "git", variant: "commit", hot: true })',
            'ent("hist", "arrayCells", 7, 0, { label: "history", variant: "c1|c2|c3", open: Math.floor(progress*2) })',
        ], ['link("a", "dev", "repo")', 'link("b", "repo", "hist")'], ['token("t", "a", progress, "packet", true)']),
        "se-review": S(title, [
            'ent("pr", "monitor", 0, 0, { label: "pull request", variant: "diff", hot: true })',
            'ent("rev", "developer", 4, 0, { label: "reviewer", hot: true })',
            'ent("ok", "pipelineStage", 7, 0, { label: "approve", hot: progress > 0.6 })',
        ], ['link("a", "pr", "rev")', 'link("b", "rev", "ok")'], ['token("t", "a", progress, "letter", true)']),
        "se-ci": S(title, [
            'ent("s0", "pipelineStage", 0, 0, { label: "build", hot: step === 0 })',
            'ent("s1", "pipelineStage", 3, 0, { label: "lint", hot: step === 1 })',
            'ent("s2", "pipelineStage", 6, 0, { label: "unit", hot: step >= 2 })',
            'ent("art", "serverRack", 9, 0, { label: "artifact", open: step >= 2 ? 1 : 0 })',
        ], ['link("a", "s0", "s1")', 'link("b", "s1", "s2")', 'link("c", "s2", "art")'],
           ['token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "packet", true)'],
           None, None, 'frameAround([[0,0],[9,0]], 120)'),
        "se-tests": S(title, [
            'ent("unit", "pipelineStage", 0, -1, { label: "unit", hot: step === 0 })',
            'ent("int", "pipelineStage", 3, 0, { label: "integration", hot: step === 1 })',
            'ent("e2e", "pipelineStage", 6, 1, { label: "e2e", hot: step >= 2 })',
        ], ['link("a", "unit", "int")', 'link("b", "int", "e2e")'], ['token("t", step < 1 ? "a" : "b", progress, "bit", true)']),
        "se-deploy": S(title, [
            'ent("ci", "pipelineStage", 0, 0, { label: "build", hot: step === 0 })',
            'ent("stg", "serverRack", 3.5, -1, { label: "staging", open: 1, hot: step === 1 })',
            'ent("prod", "serverRack", 3.5, 1, { label: "production", open: step >= 2 ? 2 : 0, hot: step >= 2 })',
            'ent("rb", "pipelineStage", 7, 0, { label: "rollback", hot: choice.mode === "b" })',
        ], ['link("a", "ci", "stg")', 'link("b", "stg", "prod")', 'link("c", "prod", "rb", "dashed")'],
           ['token("t", step < 2 ? "a" : "b", progress, "packet", true)']),
        "se-flag": S(title, [
            'ent("code", "laptop", 0, 0, { label: "code", open: 1 })',
            'ent("flag", "pipelineStage", 3.5, 0, { label: "flag", hot: true })',
            'ent("users", "phone", 7, 0, { label: "10% users", hot: progress > 0.4 })',
        ], ['link("a", "code", "flag")', 'link("b", "flag", "users")'], ['token("t", "b", progress, "request", true)']),
        "se-log": S(title, [
            'ent("req", "phone", 0, 0, { label: "request", hot: true })',
            'ent("svc", "serverRack", 3.5, 0, { label: "service", open: 1 })',
            'ent("logs", "monitor", 7, 0, { label: "logs", variant: "trace-id", hot: true })',
        ], ['link("a", "req", "svc")', 'link("b", "svc", "logs")'], ['token("t", "a", progress, "request", true)']),
        "se-contract": S(title, [
            'ent("api", "monitor", 0, 0, { label: "OpenAPI", variant: "schema", hot: true })',
            'ent("client", "laptop", 4, -1, { label: "client", open: 1 })',
            'ent("server", "serverRack", 4, 1, { label: "server", open: 1 })',
        ], ['link("a", "api", "client")', 'link("b", "api", "server")'], ['token("t", "a", progress, "packet")']),
        "se-seam": S(title, [
            'ent("old", "serverRack", 0, 0, { label: "legacy", open: 1, dim: progress > 0.5 })',
            'ent("seam", "pipelineStage", 3.5, 0, { label: "seam", hot: true })',
            'ent("new", "serverRack", 7, 0, { label: "new module", open: 2, hot: progress > 0.5 })',
        ], ['link("a", "old", "seam")', 'link("b", "seam", "new")'], ['token("t", "b", progress, "packet", true)']),
        "se-incident": S(title, [
            'ent("det", "pipelineStage", 0, 0, { label: "detect", hot: step === 0 })',
            'ent("mit", "pipelineStage", 3, 0, { label: "mitigate", hot: step === 1 })',
            'ent("fix", "pipelineStage", 6, 0, { label: "fix", hot: step === 2 })',
            'ent("post", "pipelineStage", 9, 0, { label: "postmortem", hot: step >= 3 })',
        ], ['link("a", "det", "mit")', 'link("b", "mit", "fix")', 'link("c", "fix", "post")'],
           ['token("t", (["a","b","c"] as const)[Math.min(2, step)], progress, "bit", true)'],
           None, None, 'frameAround([[0,0],[9,0]], 120)'),
    }
    return m[lid]

domain_file("softwareEng.ts", "SE_SCENES", [
    ("se-commit", "Commit chain"),
    ("se-review", "Code review"),
    ("se-ci", "CI"),
    ("se-tests", "Test layers"),
    ("se-deploy", "Deploy and rollback"),
    ("se-flag", "Feature flag"),
    ("se-log", "One request's log"),
    ("se-contract", "API contract"),
    ("se-seam", "Seam"),
    ("se-incident", "Incident timeline"),
], se)

index = '''import type { SceneGraph } from "../types";
import { camera, ent, scene } from "../build";
import { NETWORK_SCENES, type SceneCtx } from "./networks";
import { OS_SCENES } from "./os";
import { ARCH_SCENES } from "./arch";
import { DSA_SCENES } from "./dsa";
import { DB_SCENES } from "./database";
import { SEC_SCENES } from "./security";
import { ML_SCENES } from "./ml";
import { CLOUD_SCENES } from "./cloud";
import { SD_SCENES } from "./systemDesign";
import { SE_SCENES } from "./softwareEng";

const ALL: Record<string, (ctx: SceneCtx) => SceneGraph> = {
  ...NETWORK_SCENES,
  ...OS_SCENES,
  ...ARCH_SCENES,
  ...DSA_SCENES,
  ...DB_SCENES,
  ...SEC_SCENES,
  ...ML_SCENES,
  ...CLOUD_SCENES,
  ...SD_SCENES,
  ...SE_SCENES,
};

export function sceneForLesson(id: string, ctx: SceneCtx): SceneGraph {
  const build = ALL[id];
  if (build) return build(ctx);
  return scene({
    title: id,
    camera: camera(-300, -220, 800, 500),
    entities: [ent("dev", "developer", 0, 0, { label: id, hot: true })],
  });
}

export function migratedLessonIds(): string[] {
  return Object.keys(ALL);
}
'''
(ROOT / "index.ts").write_text(index, encoding="utf-8")
print("index.ts", "count check via ALL")
print("done")
