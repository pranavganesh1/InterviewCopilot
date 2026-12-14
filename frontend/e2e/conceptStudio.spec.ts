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

test("Catalog lists ready lessons across domains", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/concept-studio");

  await expect(page.getByTestId("nav-concept-studio-header")).toBeVisible();
  await expect(page.getByRole("heading", { name: /Learn how systems actually work/i })).toBeVisible();
  await expect(page.getByTestId("lesson-link-os-paging")).toBeVisible();
  await expect(page.getByTestId("lesson-link-os-page-fault")).toBeVisible();
  await expect(page.getByTestId("lesson-link-os-processes")).toBeVisible();
  await page.getByRole("button", { name: /Computer networks/ }).click();
  await expect(page.getByTestId("lesson-link-net-packet")).toBeVisible();
  await page.getByTestId("concept-studio-domains").getByRole("button", { name: /Operating systems/ }).click();
  await page.getByTestId("lesson-link-os-paging").click();
  await expect(page.getByRole("heading", { name: "Paging" })).toBeVisible();
  await expect(page.getByTestId("paging-workspace")).toBeVisible();
  await expect(page.getByTestId("paging-stage")).toBeVisible();
  await expect(page.locator("svg.stage-svg")).toBeVisible();
  await page.getByTestId("paging-step-physical").click({ force: true });
  await expect(page.getByTestId("paging-stage")).toBeVisible();
});

test("Paging lesson fits the mobile width", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/concept-studio/lessons/os-paging");
  await expect(page.getByTestId("paging-stage")).toBeVisible();
  const box = await page.getByTestId("paging-stage").boundingBox();
  expect(box?.width ?? 0).toBeLessThanOrEqual(390);
});

test("DNS lesson uses storytelling workspace", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/concept-studio/lessons/net-dns");
  await expect(page.getByTestId("lesson-workspace")).toBeVisible();
  await expect(page.locator("svg.stage-svg")).toBeVisible();
  await page.getByTestId("lesson-next").click();
  await expect(page.getByTestId("lesson-stage")).toBeVisible();
});
