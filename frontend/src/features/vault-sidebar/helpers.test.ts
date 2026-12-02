import { describe, expect, it } from "vitest";
import type { VaultItem } from "../../lib/api";
import {
  achievementDetail,
  buildTabs,
  createErrorText,
  educationFields,
  experienceFields,
  groupItems,
  labelledProjectRows,
  summaryLine,
  techList,
} from "./helpers";

const item = (over: Partial<VaultItem> = {}): VaultItem => ({
  id: "v1",
  category: "project",
  title: "Example",
  ...over,
});

describe("vault sidebar pure helpers", () => {
  it("splits technology lists on commas, pipes and slashes", () => {
    expect(
      techList(item({ details: { technologies: " React, |Node/Go , " } })),
    ).toEqual(["React", "Node", "Go"]);
    expect(techList(item({ details: { tools: "Python" } }))).toEqual(["Python"]);
    expect(techList(item())).toEqual([]);
  });

  it("picks the first available summary field", () => {
    expect(
      summaryLine(
        item({ details: { purpose: "Fix paging", outcome: "Shipped" } }),
      ),
    ).toBe("Fix paging");
    expect(summaryLine(item({ details: { outcome: " Shipped " } }))).toBe("Shipped");
    expect(summaryLine(item())).toBe("");
  });

  it("labels project rows and collapses duplicate labels", () => {
    const rows = labelledProjectRows(
      item({
        details: {
          purpose: "Why",
          technologies: "React",
          tools: "Node",
          outcome: "Result",
        },
      }),
    );
    expect(rows.map((r) => r.label)).toEqual([
      "Problem",
      "Tools",
      "Outcome",
    ]);
    expect(rows[1].value).toBe("React");
  });

  it("groups items by category including case variants", () => {
    const grouped = groupItems([
      item({ id: "s", category: "skill" }),
      item({ id: "p", category: "project" }),
      item({ id: "e", category: "education" }),
      item({ id: "i", category: "Internship" }),
      item({ id: "a", category: "ACHIEVEMENT" }),
      item({ id: "x", category: "other" }),
    ]);
    expect(grouped.skills.map((i) => i.id)).toEqual(["s"]);
    expect(grouped.projects.map((i) => i.id)).toEqual(["p"]);
    expect(grouped.education.map((i) => i.id)).toEqual(["e"]);
    expect(grouped.experience.map((i) => i.id)).toEqual(["i"]);
    expect(grouped.achievements.map((i) => i.id)).toEqual(["a"]);
  });

  it("derives education, experience and achievement display fields", () => {
    expect(
      educationFields(
        item({ title: "BSc", details: { school: "MIT", year: "2024" } }),
      ),
    ).toEqual({ institution: "MIT", degree: "BSc", dates: "2024" });
    expect(
      experienceFields(
        item({ title: "Intern", details: { company: "Acme", impact: "x" } }),
      ),
    ).toEqual({ org: "Acme", role: "Intern", dates: "", summary: "" });
    expect(achievementDetail(item({ details: { impact: "Won a prize" } }))).toBe(
      "Won a prize",
    );
  });

  it("builds the tab descriptor with a zero-count resume tab", () => {
    const tabs = buildTabs({
      skills: 1,
      projects: 2,
      education: 0,
      experience: 3,
      achievements: 4,
    });
    expect(tabs.map((t) => t.id)).toEqual([
      "skills",
      "projects",
      "education",
      "experience",
      "achievements",
      "resume",
    ]);
    expect(tabs[5].count).toBe(0);
  });

  it("normalises create errors to a display string", () => {
    expect(createErrorText(new Error("boom"), false)).toBe("boom");
    expect(createErrorText(null, true)).toBe("Could not add this vault item.");
    expect(createErrorText(null, false)).toBeNull();
  });
});
