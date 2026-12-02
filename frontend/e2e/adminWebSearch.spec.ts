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
  await page.route("**/api/v1/auth/csrf", (route) =>
    route.fulfill({
      status: 200,
      headers: {
        "set-cookie": "ic_csrf=test-csrf-token; Path=/; SameSite=Lax",
      },
      json: { csrf_token: "test-csrf-token" },
    }),
  );
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/auth/refresh", (route) =>
    route.fulfill({ status: 204 }),
  );
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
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
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({ json: {} }),
  );
}

test("admin saves web search settings and tests connection", async ({ page }) => {
  await mockShell(page);
  let state = {
    enabled: true,
    url: "http://searxng:8080",
    max_results: 5,
  };
  await page.route("**/api/v1/admin/providers", (route) =>
    route.fulfill({ json: { credentials: [] } }),
  );
  await page.route("**/api/v1/admin/settings/websearch", async (route) => {
    const req = route.request();
    if (req.method() === "GET") {
      return route.fulfill({ json: state });
    }
    if (req.method() === "PUT") {
      state = req.postDataJSON();
      return route.fulfill({ json: state });
    }
    return route.fallback();
  });
  await page.route("**/api/v1/admin/settings/websearch/test", (route) =>
    route.fulfill({ json: { ok: true, hits: 4, error: null } }),
  );

  await page.goto("/admin/providers");
  const section = page.getByTestId("websearch-settings");
  await expect(section).toBeVisible();
  await expect(page.getByTestId("websearch-url")).toHaveValue("http://searxng:8080");
  await expect(page.getByTestId("websearch-max-results")).toHaveValue("5");

  await page.getByTestId("websearch-enabled").uncheck();
  await page.getByTestId("websearch-url").fill("https://search.internal:8443");
  await page.getByTestId("websearch-max-results").fill("7");
  await page.getByTestId("websearch-save").click();
  await expect(page.getByTestId("websearch-notice")).toContainText("Saved");

  await page.getByTestId("websearch-test").click();
  await expect(page.getByTestId("websearch-test-result")).toContainText("4 hits");
});

test("session insight shows web sources", async ({ page }) => {
  await mockShell(page);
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
        concepts: [],
        path: [],
        web_sources: [
          "https://docs.python.org/3/tutorial/datastructures.html",
          "https://en.wikipedia.org/wiki/Hash_table",
        ],
      },
    }),
  );

  await page.goto("/admin/sessions/s1");
  const sources = page.getByTestId("web-sources");
  await expect(sources).toBeVisible();
  await expect(sources).toContainText(
    "https://docs.python.org/3/tutorial/datastructures.html",
  );
  await expect(sources).toContainText(
    "https://en.wikipedia.org/wiki/Hash_table",
  );
});
