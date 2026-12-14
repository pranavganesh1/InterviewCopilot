import DataCentreWorld from "../r3f/DataCentreWorld";
import type { Picture } from "../shared/iso";

/** Cloud / data-centre lessons use licensed CC0 rack GLBs via React Three Fiber. */
export default function DataHall({ picture, progress }: { picture: Picture; progress: number }) {
  return <DataCentreWorld picture={picture} progress={progress} />;
}
