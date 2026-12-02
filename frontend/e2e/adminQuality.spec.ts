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
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 0, exhausted: 0, by_module: {} } }),
  );
  await page.route("**/api/v1/admin/insights/quality**", (route) =>
    route.fulfill({
      json: {
        points: [
          {
            day: "2026-12-01",
            metric: "completion_rate",
            dimension: "",
            value: 0.75,
          },
          {
            day: "2026-12-01",
            metric: "vague_acceptance_rate",
            dimension: "interview-chat|default",
            value: 0.2,
          },
        ],
        evals: [
          {
            day: "2026-12-01",
            metric: "eval_vague_accepted_rate",
            dimension: "interview-chat|default",
            value: 0.5,
          },
        ],
      },
    }),
  );
}

test("quality page charts provider comparison and evals", async ({ page }) => {
  await mockShell(page);
  await page.goto("/admin/quality");
  await expect(page.getByTestId("quality-charts")).toContainText("completion_rate");
  await expect(page.getByTestId("quality-comparison")).toContainText("interview-chat|default");
  await expect(page.getByTestId("quality-evals")).toContainText("eval_vague_accepted_rate");
});
