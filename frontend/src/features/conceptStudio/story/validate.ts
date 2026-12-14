import { ASSET_CATALOG } from "./assets/catalog";
import type { SceneGraph } from "./types";

export type SceneIssue = { level: "error" | "warn"; message: string };

export function validateScene(graph: SceneGraph): SceneIssue[] {
  const issues: SceneIssue[] = [];
  const ids = new Set<string>();

  for (const ent of graph.entities) {
    if (ids.has(ent.id)) issues.push({ level: "error", message: `Duplicate entity id ${ent.id}` });
    ids.add(ent.id);
    if (!ASSET_CATALOG[ent.asset]) {
      issues.push({ level: "error", message: `Missing asset "${ent.asset}" for entity ${ent.id}` });
    }
  }

  for (const link of graph.links) {
    if (!ids.has(link.from)) issues.push({ level: "error", message: `Link ${link.id} from missing ${link.from}` });
    if (!ids.has(link.to)) issues.push({ level: "error", message: `Link ${link.id} to missing ${link.to}` });
  }

  for (const tok of graph.tokens) {
    if (!graph.links.some((l) => l.id === tok.linkId)) {
      issues.push({ level: "error", message: `Token ${tok.id} references missing link ${tok.linkId}` });
    }
    if (tok.t < 0 || tok.t > 1) {
      issues.push({ level: "warn", message: `Token ${tok.id} t=${tok.t} outside 0..1` });
    }
  }

  for (const lab of graph.labels) {
    if (!ids.has(lab.anchorId)) {
      issues.push({ level: "error", message: `Label ${lab.id} anchor missing ${lab.anchorId}` });
    }
  }

  if (!graph.camera || graph.camera.w <= 0 || graph.camera.h <= 0) {
    issues.push({ level: "error", message: "Invalid camera viewBox" });
  }

  return issues;
}
