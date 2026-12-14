import type { StudioSpec } from "../../engine/studio";
import { cloudLessons } from "./cloud";
import { databaseLessons } from "./database";
import { dsaLessons } from "./dsa";
import { mlLessons } from "./ml";
import { networkLessons } from "./networks";
import { securityLessons } from "./security";
import { softwareEngLessons } from "./softwareEng";
import { systemDesignLessons } from "./systemDesign";

export const STUDIO_LESSONS: StudioSpec[] = [
  ...networkLessons,
  ...dsaLessons,
  ...databaseLessons,
  ...securityLessons,
  ...mlLessons,
  ...cloudLessons,
  ...systemDesignLessons,
  ...softwareEngLessons,
];

export function studioById(id: string): StudioSpec | undefined {
  return STUDIO_LESSONS.find((lesson) => lesson.id === id);
}
