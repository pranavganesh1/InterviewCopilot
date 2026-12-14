import SceneRenderer from "../../story/SceneRenderer";
import { sceneForLesson } from "../../story/scenes";
import type { Picture } from "../shared/iso";

/** Cloud lessons use the SVG storytelling engine (no OrbitControls / R3F path). */
export default function DataHall({ picture, progress }: { picture: Picture; progress: number }) {
  const title = typeof picture.title === "string" ? picture.title : "Load balancer";
  const replicas = typeof picture.replicas === "number" ? picture.replicas : 3;
  const graph = sceneForLesson("cloud-balance", {
    step: 2,
    progress,
    choice: { replicas: String(replicas), title },
  });
  return (
    <div className="h-full w-full">
      <SceneRenderer graph={graph} progress={progress} />
    </div>
  );
}
