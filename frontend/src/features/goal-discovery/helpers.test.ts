import { describe, expect, it } from "vitest";
import type { PreparationPreferences } from "../../lib/api";
import {
  buildChipItems,
  buildSummaryBits,
  deriveNextStep,
  isStepApplicable,
  STEP_ORDER,
} from "./helpers";

const prefs = (over: Partial<PreparationPreferences> = {}): PreparationPreferences => ({
  interests: [],
  ...over,
});

describe("goal discovery pure helpers", () => {
  it("starts with interests and walks the applicable follow-up steps in order", () => {
    expect(deriveNextStep(undefined, new Set())).toBe("interests");
    const technical = prefs({ interests: ["technical"] });
    expect(deriveNextStep(technical, new Set())).toBe("technical_role");
    expect(
      deriveNextStep(technical, new Set(["technical_role"])),
    ).toBe("technical_areas");
    expect(
      deriveNextStep(
        prefs({ interests: ["technical"], target_role: "Backend", technical_areas: ["APIs"] }),
        new Set(),
      ),
    ).toBeNull();
    expect(STEP_ORDER[0]).toBe("technical_role");
  });

  it("gates project aspects on a selected project", () => {
    expect(
      isStepApplicable("project_aspects", prefs({ interests: ["project"] })),
    ).toBe(false);
    expect(
      isStepApplicable(
        "project_aspects",
        prefs({ interests: ["project"], focus_projects: ["Atlas"] }),
      ),
    ).toBe(true);
    expect(
      isStepApplicable(
        "behavioral",
        prefs({ interests: ["behavioral"], experience_level: "student" }),
      ),
    ).toBe(false);
  });

  it("falls back to resume highlights and de-duplicates the exploring role", () => {
    const chips = buildChipItems({
      suggestedSkills: [],
      suggestedProjects: [],
      suggestedRoles: [],
      suggestedTechnicalAreas: [],
      projectOptions: [],
      projectAspectOptions: [],
      resumeHighlights: { skills: ["Python", "Go"], projects: ["Atlas"] },
    });
    expect(chips.skillItems.map((s) => s.id)).toEqual(["Python", "Go"]);
    expect(chips.highlightProjects).toEqual(["Atlas"]);
    expect(chips.roleItems.map((r) => r.id)).toEqual(["I'm still exploring"]);
    expect(chips.aspectItems).toHaveLength(6);

    const again = buildChipItems({
      suggestedSkills: [],
      suggestedProjects: [],
      suggestedRoles: ["I'm still exploring"],
      suggestedTechnicalAreas: [],
      projectOptions: [],
      projectAspectOptions: [],
    });
    expect(again.roleItems).toHaveLength(1);
  });

  it("uses project option ids and labels when provided", () => {
    const chips = buildChipItems({
      suggestedSkills: ["React"],
      suggestedProjects: ["Atlas"],
      suggestedRoles: [],
      suggestedTechnicalAreas: ["Frontend"],
      projectOptions: [{ id: "p1", label: "Atlas", subtitle: "React" }],
      projectAspectOptions: [{ id: "deep_dive", label: "Deep dive" }],
    });
    expect(chips.projectItems[0]).toEqual({
      id: "p1",
      label: "Atlas",
      subtitle: "React",
    });
    expect(chips.aspectItems[0].label).toBe("Deep dive");
    expect(chips.areaItems.map((a) => a.id)).toEqual(["Frontend"]);
  });

  it("builds the human-readable plan from selected values", () => {
    const bits = buildSummaryBits({
      selected: ["technical", "unknown"],
      options: [{ id: "technical", label: "Technical rounds" }],
      preferences: prefs({
        target_role: "Backend Intern",
        technical_areas: ["APIs"],
        focus_skills: ["Python"],
        focus_projects: ["Atlas"],
        project_aspects: ["deep_dive"],
        placement_target: "internship",
        behavioral_goals: "teamwork",
      }),
      technicalAreas: ["APIs"],
      focusSkills: ["Python"],
      focusProjects: ["Atlas"],
      projectAspects: ["deep_dive"],
      aspectItems: [{ id: "deep_dive", label: "Complete project deep dive" }],
    });
    expect(bits).toEqual([
      "Technical rounds, unknown",
      "Role: Backend Intern",
      "Areas: APIs",
      "Skills: Python",
      "Projects: Atlas",
      "Project focus: Complete project deep dive",
      "Placement: internship",
      "HR focus: teamwork",
    ]);
  });
});
