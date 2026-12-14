import type { CutawayChoice } from "../../engine/cutaway";
import type { JourneyStep } from "../../engine/journey";
import type { StudioEnvironment, StudioSpec, StudioView } from "../../engine/studio";

export function steps(
  rows: Array<[string, string, string, string, string, string?, string?]>,
): JourneyStep[] {
  return rows.map(([id, chapter, title, lead, body, look, formula]) => ({
    id,
    chapter,
    title,
    lead,
    body,
    look: look ?? lead,
    formula: formula ?? null,
  }));
}

export function choice(
  id: string,
  label: string,
  options: Array<[string, string]>,
  defaultId: string,
): CutawayChoice {
  return {
    id,
    label,
    defaultId,
    options: options.map(([oid, olabel]) => ({ id: oid, label: olabel })),
  };
}

export function lesson(
  id: string,
  objective: string,
  environment: StudioEnvironment,
  stepRows: Parameters<typeof steps>[0],
  choices: CutawayChoice[],
  checkpoint: StudioSpec["checkpoint"],
  present: StudioSpec["present"],
  objectives?: string[],
): StudioSpec {
  const built = steps(stepRows);
  if (objectives?.length && built[0]) {
    built[0] = { ...built[0], objectives };
  }
  return {
    id,
    objective,
    environment,
    steps: built,
    choices,
    checkpoint,
    present,
  };
}

export function view(
  note: string,
  readouts: Array<[string, string]>,
  picture: StudioView["picture"],
  takeaways: string[],
): StudioView {
  return {
    note,
    readouts: readouts.map(([label, value]) => ({ label, value })),
    picture,
    takeaways,
  };
}
