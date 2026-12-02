import { expect, test, type Page } from "@playwright/test";

const ADMIN = {
  id: "u1",
  email: "admin@example.com",
  name: "Admin",
  picture_url: null,
  is_admin: true,
  onboarding_completed: true,
};

async function mockShell(page: Page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: ADMIN }));
  await page.route("**/api/v1/auth/logout", (route) => route.fulfill({ json: { status: "ok" } }));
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
  await page.route("**/api/v1/admin/overview", (route) =>
    route.fulfill({
      json: {
        users: 1,
        tracks: 1,
        interviews_total: 1,
        interviews_completed: 1,
        interview_minutes: 10,
        llm_calls: 0,
        tokens_in: 0,
        tokens_out: 0,
        estimated_cost_usd: 0,
        by_day: [],
        by_model: [],
      },
    }),
  );
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 0, exhausted: 0, by_module: {} } }),
  );
  await page.route("**/api/v1/admin/insights/providers**", (route) => route.fulfill({ json: [] }));
}

test("admin sees verdict and path", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/insights/sessions?**", (route) =>
    route.fulfill({
      json: {
        items: [
          {
            session_id: "s1",
            track_subject: "Backend",
            mode: "strict",
            verdict: "hire",
            score: 0.8,
            bar_coverage: 0.5,
            avg_confidence: 0.8,
          },
        ],
        next_cursor: null,
      },
    }),
  );
  await page.route("**/api/v1/admin/insights/sessions/s1", (route) =>
    route.fulfill({
      json: {
        session_id: "s1",
        user_email: "ada@example.com",
        track_subject: "Backend",
        company: "Northwind",
        mode: "strict",
        engine: "explorative",
        status: "completed",
        hire_signal: { verdict: "hire", score: 0.8, bar_coverage: 0.5 },
        concepts: [
          {
            concept_id: "n0",
            name: "Arrays",
            bar_depth: 2,
            confidence: 0.8,
            depth: 2.5,
            attempts: 1,
            status: "met",
          },
        ],
        path: [
          {
            index: 0,
            move: "deepen",
            concept: "Arrays",
            question: "Walk through Arrays.",
            coverage: "good",
            override_reason: null,
          },
        ],
      },
    }),
  );
  await page.goto("/admin");
  await expect(page.getByTestId("recent-sessions")).toContainText("hire");
  await page.getByRole("link", { name: "Backend" }).click();
  await expect(page.getByTestId("hire-signal")).toContainText("hire");
  await expect(page.getByTestId("exploration-path")).toContainText("deepen");
  await expect(page.getByTestId("exploration-path")).toContainText("Walk through Arrays.");
});
