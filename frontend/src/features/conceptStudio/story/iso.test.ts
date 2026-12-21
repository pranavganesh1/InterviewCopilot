import { describe, expect, it } from "vitest";
import { easeInOut, iso, lerpViewBox, linkPath, viewBoxString } from "./iso";
import { validateScene } from "./validate";
import { sceneForLesson, migratedLessonIds } from "./scenes";
import { CUTAWAYS } from "../lessons";
import { STUDIO_LESSONS } from "../lessons/studio";
import { PAGING_STEPS } from "../lessons/operating-systems/memory/paging/lesson";
import { LESSONS } from "../registry";

describe("story iso", () => {
  it("projects isometric points", () => {
    const a = iso(0, 0, 0);
    const b = iso(1, 0, 0);
    expect(b.x).toBeGreaterThan(a.x);
  });

  it("lerps viewBox", () => {
    const mid = lerpViewBox({ x: 0, y: 0, w: 100, h: 100 }, { x: 10, y: 20, w: 200, h: 300 }, 0.5);
    expect(mid.w).toBeGreaterThan(100);
    expect(viewBoxString(mid)).toContain(" ");
  });

  it("builds link paths", () => {
    expect(linkPath([0, 0], [2, 1])).toMatch(/^M/);
  });

  it("eases", () => {
    expect(easeInOut(0)).toBe(0);
    expect(easeInOut(1)).toBe(1);
  });
});

describe("scene migration", () => {
  it("covers all published lessons", () => {
    const migrated = new Set(migratedLessonIds());
    const published = LESSONS.filter((l) => l.status === "published");
    expect(migrated.size).toBeGreaterThanOrEqual(100);
    for (const lesson of published) {
      expect(migrated.has(lesson.id)).toBe(true);
    }
  });

  it("builds valid graphs for every published lesson", () => {
    const published = LESSONS.filter((l) => l.status === "published");
    for (const lesson of published) {
      const steps = lesson.id === "os-paging" ? PAGING_STEPS :
        [...CUTAWAYS, ...STUDIO_LESSONS].find((spec) => spec.id === lesson.id)?.steps;
      expect(steps?.length, lesson.id).toBeGreaterThan(0);
      for (const step of steps!.keys()) {
        for (const progress of [0, 0.4, 1]) {
          const label = `${lesson.id} step ${step} at ${progress}`;
          const graph = sceneForLesson(lesson.id, { step, progress, choice: {} });
          expect(graph?.camera, label).toBeDefined();
          expect(validateScene(graph).filter((i) => i.level === "error"), label).toEqual([]);
          expect(graph.entities.length, label).toBeGreaterThan(0);
        }
      }
    }
  });
});
