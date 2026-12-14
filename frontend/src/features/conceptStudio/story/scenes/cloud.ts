// @ts-nocheck — generated scene pack (reference visual polish)
import { ent, frameAround, hud, legend, link, scene, token } from "../build";
import type { SceneGraph } from "../types";
import type { SceneCtx } from "./networks";

type Ctx = SceneCtx;

export function scene_cloud_balance(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Load balancer",
    camera: frameAround([[-3.5,-1.5],[5,1.5]], 140),
    entities: [
      ent("vip", "loadBalancer", 0, 0, { label: "VIP", hot: true }),
      ent("a", "serverRack", 4.5, -1.2, { label: "app-a", open: 1, hot: s % 2 === 0 }),
      ent("b", "serverRack", 4.5, 1.2, { label: "app-b", open: 2, hot: s % 2 === 1 }),
      ent("cli", "laptop", -3.2, 0, { label: "clients", hot: true }),
    ],
    links: [link("c", "cli", "vip", "dashed"), link("a", "vip", "a", s % 2 === 0 ? "solid" : "muted"), link("b", "vip", "b", s % 2 === 1 ? "solid" : "muted")],
    tokens: [token("t", s % 2 === 0 ? "a" : "b", p, "request", true)],
    hud: hud([["algo", "Algo", String(choice.mode ?? "rr"), true], ["status", "Request status", "Routed", true]]),
    legend: legend([["req", "request", "HTTP"]]),
  });
}

export function scene_cloud_replicas(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Stateless replicas",
    camera: frameAround([[0,-1.8],[8,2]], 130),
    entities: [
      ent("lb", "loadBalancer", 0, 0, { label: "LB" }),
      ent("r1", "serverRack", 4, -1.4, { label: "r1", open: 1, hot: true }),
      ent("r2", "serverRack", 4, 0.2, { label: "r2", open: 1, hot: Number(choice.mode ?? "2") > 1 }),
      ent("r3", "serverRack", 4, 1.8, { label: "r3", open: 1, hot: Number(choice.mode ?? "2") > 2, dim: Number(choice.mode ?? "2") <= 2 }),
      ent("db", "dbCylinder", 7.5, 0.2, { label: "shared state" }),
    ],
    links: [link("a", "lb", "r1"), link("b", "lb", "r2"), link("c", "r1", "db", "dashed")],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["n", "Replicas", String(choice.mode ?? "2"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_queue(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Queue",
    camera: frameAround([[0,0],[8.5,0]], 150),
    entities: [
      ent("prod", "serverRack", 0, 0, { label: "producer", open: 1, hot: true }),
      ent("q", "arrayCells", 4, 0, { label: "queue", variant: "j1|j2|j3|j4", open: choice.mode === "high" ? 3 : 1, hot: true }),
      ent("w", "serverRack", 8, 0, { label: "worker", open: 2, hot: true }),
    ],
    links: [link("a", "prod", "q", "dashed"), link("b", "q", "w", "solid", true)],
    tokens: [token("t", "a", p, "request", true)],
    hud: hud([["depth", "Depth", String(choice.mode ?? "low"), true]]),
    legend: legend([["req", "request", "job"]]),
  });
}

export function scene_cloud_objects(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Object storage",
    camera: frameAround([[0,-1.2],[8,0.5]], 150),
    entities: [
      ent("app", "laptop", 0, 0, { label: "app", hot: true }),
      ent("obj", "cloudNode", 4, 0, { label: "objects", hot: true }),
      ent("cdn", "cloudNode", 7.5, -1, { label: "edge", hot: choice.mode === "get" }),
    ],
    links: [link("a", "app", "obj", "dashed"), link("b", "obj", "cdn", choice.mode === "get" ? "solid" : "muted")],
    tokens: [token("t", "a", p, choice.mode === "put" ? "request" : "packet", true)],
    hud: hud([["op", "Op", String(choice.mode ?? "put"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_leader(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Leader",
    camera: frameAround([[0,-1.5],[7,1.5]], 140),
    entities: [
      ent("L", "serverRack", 3.5, -1.2, { label: "leader", open: 2, hot: true }),
      ent("f1", "serverRack", 0.5, 1.2, { label: "follower", open: 1 }),
      ent("f2", "serverRack", 6.5, 1.2, { label: "follower", open: 1 }),
    ],
    links: [link("a", "L", "f1", "dashed"), link("b", "L", "f2", "dashed")],
    tokens: [token("t", "a", p, "packet", true)],
    hud: hud([["vote", "State", String(choice.mode ?? "stable"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_lag(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Replication lag",
    camera: frameAround([[0,0],[6.5,2]], 150),
    entities: [
      ent("p", "dbCylinder", 0, 0, { label: "primary", hot: true }),
      ent("r", "dbCylinder", 6, 0, { label: "replica", hot: true }),
      ent("lag", "pipelineStage", 3, 1.8, { label: choice.mode === "sync" ? "sync" : "lag", hot: choice.mode !== "sync" }),
    ],
    links: [link("a", "p", "r", choice.mode === "sync" ? "solid" : "dashed", true)],
    tokens: [token("t", "a", choice.mode === "sync" ? 1 : p * 0.6, "packet", true)],
    hud: hud([["mode", "Mode", String(choice.mode ?? "async"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_cache(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Cache aside",
    camera: frameAround([[0,0],[7.5,0]], 150),
    entities: [
      ent("cli", "laptop", 0, 0, { label: "client", hot: true }),
      ent("cache", "pipelineStage", 3.5, 0, { label: "cache", hot: true }),
      ent("db", "dbCylinder", 7, 0, { label: "DB", hot: choice.mode === "miss" }),
    ],
    links: [link("a", "cli", "cache"), link("b", "cache", "db", choice.mode === "miss" ? "solid" : "muted", choice.mode === "miss")],
    tokens: [token("t", choice.mode === "miss" ? "b" : "a", p, "request", true)],
    hud: hud([["hit", "Result", String(choice.mode ?? "hit"), true], ["status", "Request status", choice.mode === "miss" ? "Loading" : "HIT", true]]),
    legend: legend([]),
  });
}

export function scene_cloud_shard(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Shard",
    camera: frameAround([[0,-1.5],[5,1.5]], 150),
    entities: [
      ent("router", "loadBalancer", 0, 0, { label: "router", hot: true }),
      ent("s0", "dbCylinder", 4.5, -1.2, { label: "shard 0" }),
      ent("s1", "dbCylinder", 4.5, 1.2, { label: "shard 1", hot: true }),
    ],
    links: [link("a", "router", "s0", "muted"), link("b", "router", "s1", "dashed", true)],
    tokens: [token("t", "b", p, "packet", true)],
    hud: hud([["key", "Key", String(choice.mode ?? "user"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_failover(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Failover",
    camera: frameAround([[0.5,-2.2],[6,0.5]], 140),
    entities: [
      ent("pri", "serverRack", 1, 0, { label: "primary", open: choice.mode === "fail" ? 0 : 2, dim: choice.mode === "fail", hot: choice.mode !== "fail" }),
      ent("stby", "serverRack", 5.5, 0, { label: "standby", open: 2, hot: choice.mode === "fail" }),
      ent("lb", "loadBalancer", 3.2, -2, { label: "LB", hot: true }),
    ],
    links: [link("a", "lb", "pri", choice.mode === "fail" ? "muted" : "solid"), link("b", "lb", "stby", choice.mode === "fail" ? "solid" : "dashed")],
    tokens: [token("t", choice.mode === "fail" ? "b" : "a", p, "request", true)],
    hud: hud([["evt", "Event", String(choice.mode ?? "healthy"), true]]),
    legend: legend([]),
  });
}

export function scene_cloud_region(ctx: Ctx): SceneGraph {
  const { step, progress, choice } = ctx;
  void choice;
  const p = Math.min(1, Math.max(0, progress));
  const s = step;
  return scene({
    title: "Region",
    camera: frameAround([[0,-1.2],[7.5,1.6]], 140),
    entities: [
      ent("ua", "house", 0, 0, { label: "users A", hot: choice.mode !== "b" }),
      ent("ra", "cloudNode", 3.5, -1, { label: "region A", hot: choice.mode !== "b" }),
      ent("rb", "cloudNode", 3.5, 1.4, { label: "region B", hot: choice.mode === "b" }),
      ent("ub", "office", 7, 0.2, { label: "users B", hot: choice.mode === "b" }),
    ],
    links: [link("a", "ua", "ra", choice.mode !== "b" ? "solid" : "muted"), link("b", "ub", "rb", choice.mode === "b" ? "solid" : "muted"), link("c", "ra", "rb", "dashed")],
    tokens: [token("t", choice.mode === "b" ? "b" : "a", p, "request", true)],
    hud: hud([["pref", "Prefer", String(choice.mode ?? "a"), true]]),
    legend: legend([]),
  });
}



export const CLOUD_SCENES: Record<string, (ctx: Ctx) => SceneGraph> = {
  "cloud-balance": scene_cloud_balance,
  "cloud-replicas": scene_cloud_replicas,
  "cloud-queue": scene_cloud_queue,
  "cloud-objects": scene_cloud_objects,
  "cloud-leader": scene_cloud_leader,
  "cloud-lag": scene_cloud_lag,
  "cloud-cache": scene_cloud_cache,
  "cloud-shard": scene_cloud_shard,
  "cloud-failover": scene_cloud_failover,
  "cloud-region": scene_cloud_region,
};
