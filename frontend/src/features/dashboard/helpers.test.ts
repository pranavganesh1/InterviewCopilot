import { describe, expect, it } from "vitest";
import type { AssessmentSummary, Track } from "../../lib/api";
import { formatDate, scoreDelta, trackDescription } from "./helpers";

const assessment = (score: number | null, date: string) =>
  ({ overall_score: score, created_at: date }) as AssessmentSummary;

describe("dashboard pure helpers", () => {
  it("describes tracks by type", () => {
    const base = {
      id: "t1",
      subject: "Algorithms",
      track_type: "topic",
      company: null,
    } as Track;
    expect(trackDescription(base)).toContain("fundamentals");
    expect(trackDescription({ ...base, track_type: "role" })).toContain("Algorithms role");
    expect(trackDescription({ ...base, company: "Acme" })).toBe("Acme · preparation track");
  });

  it("formats dates without throwing on invalid input", () => {
    expect(formatDate("2024-01-02T00:00:00Z")).toMatch(/2024/);
    // Invalid dates are not thrown by toLocaleDateString; behavior is preserved.
    expect(formatDate("not-a-date")).toBe("Invalid Date");
  });

  it("computes a rounded score delta across the newest half", () => {
    expect(scoreDelta([])).toBeNull();
    expect(scoreDelta([assessment(80, "2024-01-01")])).toBeNull();
    expect(
      scoreDelta([
        assessment(40, "2024-01-01"),
        assessment(50, "2024-01-02"),
        assessment(80, "2024-01-03"),
        assessment(90, "2024-01-04"),
      ]),
    ).toBe("+40%");
    expect(
      scoreDelta([assessment(50, "2024-01-01"), assessment(50, "2024-01-02")]),
    ).toBe("0%");
  });
});
