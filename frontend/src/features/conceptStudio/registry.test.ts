import { describe, expect, it } from "vitest";
import { CUTAWAYS } from "./lessons";
import { STUDIO_LESSONS, studioById } from "./lessons/studio";
import { LESSONS, lessonById, publishedLessons } from "./registry";

describe("lesson registry", () => {
  it("publishes all 100 catalog lessons with playable players", () => {
    expect(LESSONS).toHaveLength(100);
    expect(new Set(LESSONS.map((lesson) => lesson.id)).size).toBe(100);
    const published = publishedLessons();
    expect(published).toHaveLength(100);
    expect(LESSONS.filter((lesson) => lesson.status === "planned")).toHaveLength(0);
    expect(CUTAWAYS).toHaveLength(20);
    expect(STUDIO_LESSONS).toHaveLength(79);
    expect(studioById("net-packet")?.id).toBe("net-packet");
    expect(lessonById("arch-cores")?.simulation).toBe("cores.pair");
    expect(CUTAWAYS.filter((lesson) => lesson.id === "arch-cores")).toHaveLength(1);
    expect(lessonById("os-processes")?.status).toBe("published");
    expect(lessonById("sec-isolation")?.status).toBe("published");
    expect(lessonById("net-packet")?.status).toBe("published");
    for (const lesson of STUDIO_LESSONS) {
      expect(lessonById(lesson.id)?.status).toBe("published");
      expect(lesson.steps.length).toBeGreaterThanOrEqual(4);
      expect(lesson.checkpoint.options.length).toBeGreaterThan(1);
    }
  });
});
