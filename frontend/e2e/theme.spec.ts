import { expect, test, type Page } from "@playwright/test";

// Dark mode: System (default) / Light / Dark preference stored in
// localStorage "ic-theme", applied as a `dark` class on <html> before first
// paint by public/theme-init.js and kept live by src/lib/theme.ts.

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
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
});

const htmlIsDark = (page: Page) =>
  page.evaluate(() => document.documentElement.classList.contains("dark"));

test("toggle cycles system → light → dark, switches <html> class and persists", async ({
  page,
}) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const toggle = page.getByTestId("theme-toggle");
  await expect(toggle).toHaveAttribute("data-theme-preference", "system");
  expect(await htmlIsDark(page)).toBe(false);

  await toggle.click();
  await expect(toggle).toHaveAttribute("data-theme-preference", "light");
  expect(await htmlIsDark(page)).toBe(false);

  await toggle.click();
  await expect(toggle).toHaveAttribute("data-theme-preference", "dark");
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);
  expect(await page.evaluate(() => localStorage.getItem("ic-theme"))).toBe("dark");

  await page.reload();
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);
  await expect(page.getByTestId("theme-toggle")).toHaveAttribute(
    "data-theme-preference",
    "dark",
  );

  // Back to System (light OS) clears the class.
  await page.getByTestId("theme-toggle").click();
  await expect(page.getByTestId("theme-toggle")).toHaveAttribute(
    "data-theme-preference",
    "system",
  );
  await expect(page.locator("html")).not.toHaveClass(/\bdark\b/);
});

test("System preference follows prefers-color-scheme live", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await expect(page.getByTestId("theme-toggle")).toHaveAttribute(
    "data-theme-preference",
    "system",
  );
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);

  await page.emulateMedia({ colorScheme: "light" });
  await expect(page.locator("html")).not.toHaveClass(/\bdark\b/);

  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);
});

test("explicit Light overrides a dark OS preference", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("ic-theme", "light"));
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await expect(page.getByTestId("theme-toggle")).toHaveAttribute(
    "data-theme-preference",
    "light",
  );
  expect(await htmlIsDark(page)).toBe(false);
});

test("no light flash: dark class is set before first paint", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("ic-theme", "dark"));
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  // At DOMContentLoaded the blocking head script has run; the deferred app
  // module may not have, so this proves the class does not depend on React.
  expect(await htmlIsDark(page)).toBe(true);
  // Stronger: the class is already present when the head is parsed.
  const response = await page.request.get("/");
  const html = await response.text();
  const headScript = html.indexOf('src="/theme-init.js"');
  expect(headScript).toBeGreaterThan(-1);
  expect(headScript).toBeLessThan(html.indexOf("</head>"));
  // And the page background is the dark token from the first frame.
  const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  expect(bg).not.toBe("rgb(248, 249, 254)");
});

test("narrow screens switch theme from the profile menu", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 700 });
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  await expect(page.getByTestId("theme-toggle")).toBeHidden();
  await page.getByTestId("nav-profile").click();
  const item = page.getByTestId("theme-toggle-menuitem");
  await expect(item).toHaveText(/Theme: System/);
  await item.click();
  await expect(item).toHaveText(/Theme: Light/);
  await item.click();
  await expect(item).toHaveText(/Theme: Dark/);
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);
});
