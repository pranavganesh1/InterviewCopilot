import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

test("report shows habits to work on", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/sessions/s1/summary", (route) =>
    route.fulfill({ status: 404, json: { detail: "summary_unavailable" } }),
  );
  await page.route("**/api/v1/sessions/s1/report", (route) =>
    route.fulfill({
      json: {
        id: "r1",
        session_id: "s1",
        content: {
          report_version: 1,
          session_mode: "strict",
          summary_overview: "Solid structure.",
          coverage_status: "PARTIAL",
          question_assessments: [],
          competency_assessments: [],
          strengths: [],
          improvement_areas: [],
          unassessed_topics: [],
          recommendations: [],
        },
        overall_score: 60,
        performance_level: "Developing",
        questions_attempted: 4,
        max_turns: 15,
        created_at: "2026-12-02T00:00:00Z",
        habits: [
          { pattern: "hedging", occurrences: 3, opportunities: 4, rate: 0.75 },
          { pattern: "no_example", occurrences: 3, opportunities: 6, rate: 0.5 },
        ],
      },
    }),
  );
  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByTestId("habits")).toContainText("Habits to work on");
  await expect(page.getByTestId("habit-row").first()).toContainText("Commit to the claim");
});
