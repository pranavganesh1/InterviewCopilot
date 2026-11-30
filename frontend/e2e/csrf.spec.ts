import { expect, test, type Page } from "@playwright/test";

const CSRF = "e2e-csrf-token-1234567890";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

type Headers = Record<string, string>;

async function mockShell(page: Page, onCsrfFetch?: () => void) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/auth/refresh", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/v1/auth/csrf", async (route) => {
    onCsrfFetch?.();
    await route.fulfill({
      status: 200,
      contentType: "application/json",
      headers: { "Set-Cookie": `ic_csrf=${CSRF}; Path=/; SameSite=Lax` },
      body: JSON.stringify({ status: "ok" }),
    });
  });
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
}

async function createTrackFromUi(page: Page): Promise<Headers[]> {
  const headers: Headers[] = [];
  await page.route("**/api/v1/tracks", async (route) => {
    if (route.request().method() === "POST") {
      headers.push(route.request().headers());
      await route.fulfill({
        status: 201,
        json: {
          track: {
            id: "t-csrf",
            track_type: "topic",
            subject: "DBMS",
            company: null,
            status: "active",
            created_at: "2026-11-30T00:00:00Z",
          },
        },
      });
      return;
    }
    await route.fulfill({ json: [] });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "New track" }).click();
  await page.getByRole("button", { name: "DBMS" }).click();
  await page.getByRole("button", { name: "Create track" }).click();
  await expect(page.getByRole("heading", { name: "Create a new track" })).toBeHidden();
  return headers;
}

test("mutations_include_csrf_header", async ({ page }) => {
  let bootstrapCount = 0;
  await mockShell(page, () => {
    bootstrapCount += 1;
  });
  const headers = await createTrackFromUi(page);

  expect(headers).toHaveLength(1);
  expect(headers[0]["x-csrf-token"]).toBe(CSRF);
  // With no ic_csrf cookie in the jar, api() bootstraps exactly once.
  expect(bootstrapCount).toBe(1);
});

test("existing csrf cookie is reused without a bootstrap request", async ({ page }) => {
  await page.context().addCookies([
    { name: "ic_csrf", value: CSRF, url: "http://localhost:4173" },
  ]);
  let bootstrapCount = 0;
  await mockShell(page, () => {
    bootstrapCount += 1;
  });
  const headers = await createTrackFromUi(page);

  expect(headers).toHaveLength(1);
  expect(headers[0]["x-csrf-token"]).toBe(CSRF);
  expect(bootstrapCount).toBe(0);
});
