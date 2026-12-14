// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_db_pages(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Table pages",
    camera: frameAround([[0,0],[8,1.5]], 150),
    entities: [
      ent("disk", "ssd", 0, 0.5, { label: "disk", hot: s === 0 }),
      ent("p0", "pageCard", 3.2, -0.8, { label: "page 0", hot: s >= 1 }),
      ent("p1", "pageCard", 4.6, 0.2, { label: "page 1", hot: s >= 2 }),
      ent("p2", "pageCard", 3.8, 1.4, { label: "page 2", dim: s < 2 }),
      ent("pool", "pipelineStage", 7.5, 0.2, { label: "buffer pool", hot: s >= 2 }),
    ],
    links: [link("a", "disk", "p0", "dashed", s >= 1), link("b", "p0", "pool", "solid", s >= 2)],
    tokens: [token("t", s < 2 ? "a" : "b", p, "bit", true)],
    hud: hud([["ps", "Page size", String(choice.mode ?? "4k"), true]]),
    legend: legend([["bit", "bit", "page I/O"]]),
  });
}

export function scene_db_btree(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "B-tree index",
    camera: frameAround([[0,-2],[8,2.8]], 140),
    entities: [
      ent("root", "treeNode", 4, -1.5, { label: "40", hot: true }),
      ent("l", "treeNode", 1.5, 0.4, { label: "10|20", hot: s >= 1 }),
      ent("r", "treeNode", 6.5, 0.4, { label: "50|70", hot: s >= 1 }),
      ent("leaf", "arrayCells", 4, 2.4, { label: "leaf keys", variant: "10|20|40|50", open: Math.floor(p * 3), hot: s >= 2 }),
    ],
    links: [link("a", "root", "l"), link("b", "root", "r"), link("c", "l", "leaf", "dashed", s >= 2)],
    tokens: [token("t", s < 2 ? "a" : "c", p, "packet", true)],
    hud: hud([["kind", "Lookup", String(choice.mode ?? "eq"), true]]),
    legend: legend([]),
  });
}

export function scene_db_plan(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Query plan",
    camera: frameAround([[0,-1.2],[7,1.2]], 150),
    entities: [
      ent("sql", "pipelineStage", 0, 0, { label: "SQL", hot: true }),
      ent("opt", "pipelineStage", 3.2, 0, { label: "optimizer", hot: s >= 1 }),
      ent("scan", "pipelineStage", 6.5, -1, { label: "seq scan", dim: choice.mode !== "seq", hot: choice.mode === "seq" }),
      ent("idx", "pipelineStage", 6.5, 1, { label: "index", dim: choice.mode === "seq", hot: choice.mode !== "seq" }),
    ],
    links: [link("a", "sql", "opt"), link("b", "opt", "scan", choice.mode === "seq" ? "solid" : "muted"), link("c", "opt", "idx", choice.mode !== "seq" ? "solid" : "muted")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["plan", "Chosen", choice.mode === "seq" ? "seq scan" : "index", true]]),
    legend: legend([]),
  });
}

export function scene_db_join(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Join",
    camera: frameAround([[0,0],[7.5,2.5]], 140),
    entities: [
      ent("build", "dbCylinder", 0, 0, { label: "build", hot: s < 2 }),
      ent("hash", "pipelineStage", 3.5, 0, { label: "hash table", hot: s >= 1 }),
      ent("probe", "dbCylinder", 7, 0, { label: "probe", hot: s >= 2 }),
      ent("out", "arrayCells", 3.5, 2.2, { label: "joined rows", variant: "r1|r2|r3", open: Math.floor(p * 2), hot: s >= 3 }),
    ],
    links: [link("a", "build", "hash"), link("b", "probe", "hash"), link("c", "hash", "out", "dashed", s >= 3)],
    tokens: [token("t", s < 2 ? "a" : "b", p, "packet", true)],
    hud: hud([["strat", "Strategy", String(choice.mode ?? "hash"), true]]),
    legend: legend([]),
  });
}

export function scene_db_wal(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Write-ahead log",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("tx", "pipelineStage", 0, 0, { label: "commit", hot: true }),
      ent("wal", "pageCard", 3.5, 0, { label: "WAL", hot: s >= 1 }),
      ent("data", "dbCylinder", 7, 0, { label: "data pages", hot: s >= 2, dim: choice.mode === "crash" && s >= 2 }),
    ],
    links: [link("a", "tx", "wal", "solid", true), link("b", "wal", "data", choice.mode === "crash" ? "muted" : "dashed", s >= 2)],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["dur", "Durable", choice.mode === "crash" ? "at risk" : "logged", choice.mode !== "crash"]]),
    legend: legend([]),
  });
}

export function scene_db_isolation(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Isolation",
    camera: frameAround([[0,-1.5],[8,1.5]], 140),
    entities: [
      ent("a", "pipelineStage", 0, -1, { label: "tx A", hot: true }),
      ent("b", "pipelineStage", 0, 1.2, { label: "tx B", hot: s >= 1 }),
      ent("row", "pageCard", 4.5, 0, { label: "row", hot: true }),
      ent("lvl", "pipelineStage", 7.5, 0, { label: String(choice.mode ?? "rc").toUpperCase(), hot: true }),
    ],
    links: [link("a", "a", "row", "dashed"), link("b", "b", "row", "dashed", s >= 1), link("c", "row", "lvl", "muted")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["lvl", "Level", String(choice.mode ?? "rc"), true]]),
    legend: legend([]),
  });
}

export function scene_db_locks(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Row locks",
    camera: frameAround([[0,-1.5],[8,1.5]], 140),
    entities: [
      ent("t1", "pipelineStage", 0, -1, { label: "writer", hot: true }),
      ent("t2", "pipelineStage", 0, 1.2, { label: "waiter", dim: choice.mode === "shared", hot: choice.mode !== "shared" }),
      ent("row", "pageCard", 4.5, 0, { label: "locked row", hot: true }),
      ent("lk", "pipelineStage", 7.5, 0, { label: choice.mode === "shared" ? "SHARED" : "EXCL", hot: true }),
    ],
    links: [link("a", "t1", "row", "solid", true), link("b", "t2", "row", choice.mode === "shared" ? "dashed" : "muted")],
    tokens: [token("t", "a", p, "bit", true)],
    hud: hud([["mode", "Lock", String(choice.mode ?? "excl"), true]]),
    legend: legend([]),
  });
}

export function scene_db_replica(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Primary and replica",
    camera: frameAround([[0,0],[7,2.5]], 140),
    entities: [
      ent("pri", "dbCylinder", 1, 0, { label: "primary", hot: choice.mode !== "replica" }),
      ent("rep", "dbCylinder", 6.5, 0, { label: "replica", hot: choice.mode === "replica" }),
      ent("cli", "laptop", 3.5, 2.2, { label: "client", hot: true }),
    ],
    links: [link("a", "pri", "rep", "dashed", true), link("b", "cli", choice.mode === "replica" ? "rep" : "pri", "solid", true)],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["role", "Talking to", String(choice.mode ?? "primary"), true]]),
    legend: legend([["pkt", "packet", "replication"]]),
  });
}

export function scene_db_pool(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Connection pool",
    camera: frameAround([[0,0],[8.5,0]], 150),
    entities: [
      ent("app", "serverRack", 0, 0, { label: "app", hot: true, open: 1 }),
      ent("pool", "arrayCells", 4, 0, { label: "pool", variant: "c1|c2|c3|c4", open: Math.floor(p * 3), hot: true }),
      ent("db", "dbCylinder", 8, 0, { label: "database", hot: s >= 1 }),
    ],
    links: [link("a", "app", "pool"), link("b", "pool", "db", "dashed", s >= 1)],
    tokens: [token("t", s < 1 ? "a" : "b", p, "request", true)],
    hud: hud([["load", "Load", String(choice.mode ?? "steady"), true]]),
    legend: legend([]),
  });
}

export function scene_db_split(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Splitting a table",
    camera: frameAround([[0,-1.5],[8,1.5]], 140),
    entities: [
      ent("big", "dbCylinder", 0, 0, { label: "huge table", hot: s === 0 }),
      ent("s0", "dbCylinder", 4, -1.2, { label: "shard A", hot: s >= 1 }),
      ent("s1", "dbCylinder", 4, 1.2, { label: "shard B", hot: s >= 1 }),
      ent("router", "pipelineStage", 7.5, 0, { label: String(choice.mode ?? "range"), hot: true }),
    ],
    links: [link("a", "big", "s0", "dashed", s >= 1), link("b", "big", "s1", "dashed", s >= 1), link("c", "s0", "router", "muted")],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["key", "Shard key", String(choice.mode ?? "range"), true]]),
    legend: legend([]),
  });
}



export const DB_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "db-pages": scene_db_pages,
  "db-btree": scene_db_btree,
  "db-plan": scene_db_plan,
  "db-join": scene_db_join,
  "db-wal": scene_db_wal,
  "db-isolation": scene_db_isolation,
  "db-locks": scene_db_locks,
  "db-replica": scene_db_replica,
  "db-pool": scene_db_pool,
  "db-split": scene_db_split,
};
