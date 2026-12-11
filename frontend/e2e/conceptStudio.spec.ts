import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
});

test("Concept Studio preview is reachable from desktop navigation", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/concept-studio");

  const nav = page.getByTestId("nav-concept-studio-header");
  await expect(nav).toBeVisible();
  await expect(nav).toContainText("Coming Soon");
  await expect(page.getByTestId("concept-studio-status")).toContainText("Coming Soon");
  await expect(
    page.getByRole("heading", { name: "Understand anything. Visually." }),
  ).toBeVisible();
  await expect(page.getByTestId("concept-studio-capability")).toHaveCount(6);
  await expect(page.getByText("AI-generated personalized courses")).toBeVisible();
  await expect(page.getByText("Integrated interview preparation")).toBeVisible();
});

test("Concept Studio is reachable from the mobile navigation menu", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/concept-studio");
  await page.getByRole("button", { name: "Open menu" }).click();

  const nav = page.getByTestId("nav-concept-studio");
  await expect(nav).toBeVisible();
  await expect(nav).toContainText("Coming Soon");
  await nav.click();
  await expect(page.getByTestId("concept-studio-status")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Understand anything. Visually." }),
  ).toBeVisible();
});
