import { describe, expect, it } from "vitest";
import { easeInOut, iso, lerpViewBox, linkPath, viewBoxString } from "./iso";
import { validateScene } from "./validate";
import { sceneForLesson, migratedLessonIds } from "./scenes";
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
      const graph = sceneForLesson(lesson.id, { step: 1, progress: 0.4, choice: {} });
      const issues = validateScene(graph).filter((i) => i.level === "error");
      expect(issues, lesson.id).toEqual([]);
      expect(graph.entities.length).toBeGreaterThan(0);
    }
  });
});
