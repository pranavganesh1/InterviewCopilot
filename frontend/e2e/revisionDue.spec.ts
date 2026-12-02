import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

test("due concepts show a practise action", async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/refresh", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({
      json: {
        dashboard: {
          completed_interviews: 0,
          average_score: null,
          total_questions_attempted: 0,
          strongest_skills: [],
          skills_needing_improvement: [],
          recommended_topics: [],
        },
        assessments: [],
      },
    }),
  );
  await page.route("**/api/v1/me/open-sessions", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/career-intelligence", (route) => route.fulfill({ json: {} }));
  await page.route("**/api/v1/me/profile-review", (route) =>
    route.fulfill({ status: 404, json: { detail: "missing" } }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({ json: { prompt: "hidden", active_run: null } }),
  );
  await page.route("**/api/v1/me/revision-due", (route) =>
    route.fulfill({
      json: [{ concept: "array", track_id: "t1", due_at: "2026-12-01T00:00:00Z" }],
    }),
  );
  await page.route("**/api/v1/tracks/t1/sessions", (route) =>
    route.fulfill({ status: 201, json: { session: { id: "s1" } } }),
  );
  await page.route("**/api/v1/sessions/s1", (route) =>
    route.fulfill({
      json: {
        session: { id: "s1", track_id: "t1", mode: "strict", status: "in_progress" },
        turns: [
          {
            turn_index: 1,
            question_area: "Arrays",
            question: "How does an array index work?",
            answer: null,
            evaluation: null,
          },
        ],
      },
    }),
  );
  await page.goto("/");
  await expect(page.getByTestId("revision-due")).toContainText("Due for revision");
  await expect(page.getByTestId("revision-due")).toContainText("array");
  await page.getByRole("button", { name: "Practise" }).click();
  await expect(page).toHaveURL(/\/tracks\/t1\/interview\/s1/);
});
