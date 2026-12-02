import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

const REPORT = {
  id: "r1",
  session_id: "s1",
  content: {
    report_version: 1,
    session_mode: "guided",
    summary_overview: "Clear on arrays.",
    coverage_status: "PARTIAL",
    question_assessments: [],
    competency_assessments: [],
    strengths: [],
    improvement_areas: [],
    unassessed_topics: [],
    recommendations: [],
  },
  overall_score: 70,
  performance_level: "Strong",
  questions_attempted: 2,
  max_turns: 15,
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/sessions/s1/report", (route) =>
    route.fulfill({ json: REPORT }),
  );
});

test("guided report shows confidence", async ({ page }) => {
  await page.route("**/api/v1/sessions/s1/summary", (route) =>
    route.fulfill({
      json: {
        concepts: [
          {
            name: "Arrays",
            confidence_band: "low",
            confidence_pct: 20,
            strengths: ["Indexed a slice"],
            gaps: ["Skipped complexity"],
          },
        ],
      },
    }),
  );
  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByTestId("concept-confidence")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Concept confidence" })).toBeVisible();
  await expect(
    page.getByText(
      "Based on how clearly and specifically you explained each concept in this session.",
    ),
  ).toBeVisible();
  await expect(page.getByTestId("concept-confidence-row").getByText("Arrays")).toBeVisible();
  await expect(page.getByText("Indexed a slice")).toBeVisible();
});

test("strict report has no confidence section", async ({ page }) => {
  await page.route("**/api/v1/sessions/s1/summary", (route) =>
    route.fulfill({ status: 404, json: { detail: "summary_unavailable" } }),
  );
  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByText("Clear on arrays.")).toBeVisible();
  await expect(page.getByTestId("concept-confidence")).toHaveCount(0);
});
