import type { SceneGraph } from "../types";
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
