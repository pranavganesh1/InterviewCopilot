import { expect, test, type Page } from "@playwright/test";

const ADMIN = {
  id: "u1",
  email: "admin@example.com",
  name: "Admin",
  picture_url: null,
  is_admin: true,
  onboarding_completed: true,
};

const OVERVIEW = {
  users: 1,
  tracks: 1,
  interviews_total: 0,
  interviews_completed: 0,
  interview_minutes: 0,
  llm_calls: 0,
  tokens_in: 0,
  tokens_out: 0,
  estimated_cost_usd: 0,
  by_day: [],
  by_model: [],
};

async function mockShell(page: Page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: ADMIN }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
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
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({ json: {} }),
  );
  await page.route("**/api/v1/admin/overview", (route) =>
    route.fulfill({ json: OVERVIEW }),
  );
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 0, exhausted: 0, by_module: {} } }),
  );
}

test("providers table shows alias stats", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/insights/providers**", (route) =>
    route.fulfill({
      json: [
        {
          alias: "interview-chat",
          calls: 4,
          error_rate: 0.25,
          p50_ms: 120,
          p95_ms: 400,
          cost_usd: 0.01,
          fallback_share: 0.5,
        },
      ],
    }),
  );
  await page.goto("/admin");
  const table = page.getByTestId("providers-table");
  await expect(table).toContainText("interview-chat");
  await expect(table).toContainText("25%");
  await expect(table).toContainText("50%");
  await expect(table).toContainText("$0.0100");
});
