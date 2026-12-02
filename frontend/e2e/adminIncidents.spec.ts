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

const OPEN_ROW = {
  id: "i1",
  fingerprint: "abc",
  phase: "INTERVIEW_TURN",
  module: "interview",
  cause: "timeout",
  entity_ids: { session_id: "s1" },
  recent_entities: [{ session_id: "s1" }],
  sample_error: "TimeoutError: slow",
  count: 3,
  attempts: 1,
  first_seen: "2026-11-30T00:00:00Z",
  last_seen: "2026-11-30T01:00:00Z",
  status: "open",
};

const EXHAUSTED_ROW = {
  ...OPEN_ROW,
  id: "i2",
  module: "feedback",
  phase: "FEEDBACK_REPORT",
  status: "exhausted",
  sample_error: "RuntimeError: stuck",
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
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({ json: {} }),
  );
  await page.route("**/api/v1/admin/overview", (route) =>
    route.fulfill({ json: OVERVIEW }),
  );
  await page.route("**/api/v1/admin/insights/providers**", (route) =>
    route.fulfill({ json: [] }),
  );
}

test("banner hidden with zero incidents", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 0, exhausted: 0, by_module: {} } }),
  );
  await page.goto("/admin");
  await expect(page.getByRole("heading", { name: "Admin · Overview" })).toBeVisible();
  await expect(page.getByTestId("incident-banner")).toHaveCount(0);
});

test("banner shows count and links", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/incidents**", (route) => {
    if (route.request().url().includes("/summary")) {
      return route.fulfill({
        json: { open: 2, exhausted: 1, by_module: { interview: 2 } },
      });
    }
    return route.fulfill({ json: [OPEN_ROW, EXHAUSTED_ROW] });
  });
  await page.goto("/admin");
  const banner = page.getByTestId("incident-banner");
  await expect(banner).toContainText("2 open, 1 exhausted");
  await banner.click();
  await expect(page).toHaveURL(/\/admin\/incidents/);
  await expect(page.getByRole("heading", { name: "Admin · Incidents" })).toBeVisible();
});

test("incidents page lists and filters", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 1, exhausted: 1, by_module: {} } }),
  );
  await page.route("**/api/v1/admin/incidents**", (route) => {
    const url = new URL(route.request().url());
    if (url.pathname.endsWith("/summary")) {
      return route.fulfill({ json: { open: 1, exhausted: 1, by_module: {} } });
    }
    const status = url.searchParams.get("status");
    const module = url.searchParams.get("module");
    let rows = [OPEN_ROW, EXHAUSTED_ROW];
    if (status) rows = rows.filter((row) => row.status === status);
    if (module) rows = rows.filter((row) => row.module === module);
    return route.fulfill({ json: rows });
  });
  await page.goto("/admin/incidents");
  const table = page.getByTestId("incidents-table");
  await expect(table).toContainText("TimeoutError: slow");
  await expect(table).toContainText("session_id:s1");
  await page.getByTestId("incident-status-filter").selectOption("open");
  await expect(table).toContainText("INTERVIEW_TURN");
  await expect(table).not.toContainText("FEEDBACK_REPORT");
  await page.getByTestId("incident-module-filter").fill("feedback");
  await expect(table).not.toContainText("INTERVIEW_TURN");
});
