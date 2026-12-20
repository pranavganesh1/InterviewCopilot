import { expect, test, type Page, type Route } from "@playwright/test";

/**
 * Model order editor, needs_key states and the llm_not_configured link. The backend
 * decides every flag (selectable providers, paid banner, track recovery, report status);
 * these tests only check that the UI renders what it is given.
 */

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

const EMPTY_ASSESSMENTS = {
  dashboard: {
    completed_interviews: 0,
    average_score: null,
    total_questions_attempted: 0,
    strongest_skills: [],
    skills_needing_improvement: [],
    recommended_topics: [],
  },
  assessments: [],
};

const credential = (provider: string, hint = "1234") => ({
  provider,
  key_hint: hint,
  base_url: null,
  model_alias: null,
  enabled: true,
  created_at: "2026-12-01T00:00:00Z",
  updated_at: "2026-12-01T00:00:00Z",
});

interface OrderState {
  entries: { provider: string; model: string; enabled: boolean }[];
  uses_admin_default: boolean;
  can_use_admin: boolean;
  selectable_providers: string[];
  has_usable_model: boolean;
}

async function mockShell(page: Page, tracks: unknown[] = []) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: tracks }));
  await page.route("**/api/v1/me/open-sessions", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({ json: EMPTY_ASSESSMENTS }),
  );
  await page.route("**/api/v1/me/career-intelligence", (route) => route.fulfill({ json: {} }));
}

/** Mock the user's provider list and order; returns what the page saved. */
async function mockOrder(page: Page, order: OrderState, credentials = ["gemini", "groq"]) {
  const saved: { body?: { entries: OrderState["entries"] } } = {};
  const tests: unknown[] = [];
  await page.route("**/api/v1/providers/me", (route) =>
    route.fulfill({
      json: {
        credentials: credentials.map((p) => credential(p)),
        configurable_providers: ["groq", "gemini", "openrouter", "nim"],
      },
    }),
  );
  await page.route("**/api/v1/providers/me/order", async (route: Route) => {
    if (route.request().method() === "PUT") {
      saved.body = route.request().postDataJSON();
      order = { ...order, entries: saved.body!.entries };
    }
    return route.fulfill({ json: order });
  });
  await page.route("**/api/v1/providers/me/order/test", async (route) => {
    const entry = route.request().postDataJSON() as { provider: string };
    tests.push(entry);
    return route.fulfill({ json: { provider: entry.provider, ok: true, error: null } });
  });
  return { saved, tests };
}

const UNPAID: OrderState = {
  entries: [{ provider: "gemini", model: "gemini-flash-latest", enabled: true }],
  uses_admin_default: false,
  can_use_admin: false,
  selectable_providers: ["gemini", "groq"],
  has_usable_model: true,
};

test("model order saves in the chosen order", async ({ page }) => {
  await mockShell(page);
  const { saved } = await mockOrder(page, UNPAID);
  await page.goto("/profile");

  await expect(page.getByTestId("order-row")).toHaveCount(1);
  await page.getByTestId("order-add").click();
  await expect(page.getByTestId("order-row")).toHaveCount(2);
  await page.getByTestId("order-provider-1").selectOption("groq");
  await page.getByTestId("order-model-1").fill("openai/gpt-oss-120b");
  await page.getByTestId("order-up-1").click(); // groq first
  await page.getByTestId("order-save").click();

  await expect(page.getByTestId("order-notice")).toHaveText("Model order saved.");
  expect(saved.body?.entries).toEqual([
    { provider: "groq", model: "openai/gpt-oss-120b", enabled: true },
    { provider: "gemini", model: "gemini-flash-latest", enabled: true },
  ]);
  await expect(page.getByTestId("order-provider-0")).toHaveValue("groq");
});

test("row can be disabled, tested and removed", async ({ page }) => {
  await mockShell(page);
  const { saved, tests } = await mockOrder(page, UNPAID);
  await page.goto("/profile");

  await page.getByTestId("order-enabled-0").uncheck();
  await page.getByTestId("order-test-0").click();
  await expect(page.getByTestId("order-test-result-0")).toHaveText("Working");
  expect(tests).toHaveLength(1);
  await page.getByTestId("order-save").click();
  await expect(page.getByTestId("order-notice")).toBeVisible();
  expect(saved.body?.entries[0].enabled).toBe(false);

  await page.getByTestId("order-remove-0").click();
  await expect(page.getByTestId("order-row")).toHaveCount(0);
  await expect(page.getByTestId("order-empty")).toHaveText(
    "Add a key and a model to start interviewing",
  );
});

test("unpaid provider select only lists providers with keys", async ({ page }) => {
  await mockShell(page);
  await mockOrder(page, { ...UNPAID, selectable_providers: ["gemini"] }, ["gemini"]);
  await page.goto("/profile");

  await expect(page.getByTestId("order-provider-0")).toBeVisible();
  const options = await page.getByTestId("order-provider-0").locator("option").allTextContents();
  expect(options).toEqual(["Google Gemini"]);
  await page.getByTestId("order-add").click();
  await expect(page.getByTestId("order-provider-1")).toBeVisible();
  const added = await page.getByTestId("order-provider-1").locator("option").allTextContents();
  expect(added).toEqual(["Google Gemini"]);
});

test("model order marks rows without key", async ({ page }) => {
  await mockShell(page);
  await mockOrder(
    page,
    {
      ...UNPAID,
      entries: [
        { provider: "gemini", model: "gemini-flash-latest", enabled: true },
        { provider: "nim", model: "nvidia/x", enabled: true },
      ],
      selectable_providers: ["gemini"],
      has_usable_model: true,
    },
    ["gemini"],
  );
  await page.goto("/profile");

  await expect(page.getByTestId("order-row")).toHaveCount(2);
  await expect(page.getByTestId("order-row-nokey")).toHaveCount(1);
  await expect(
    page.getByTestId("order-row").nth(1).getByTestId("order-row-nokey"),
  ).toBeVisible();
  // The saved row's provider stays visible even though it is no longer selectable.
  await expect(page.getByTestId("order-provider-1")).toHaveValue("nim");
});

test("paid users see the admin banner and the unusable-model hint is decided by the server", async ({
  page,
}) => {
  await mockShell(page);
  await mockOrder(
    page,
    {
      entries: [],
      uses_admin_default: true,
      can_use_admin: true,
      selectable_providers: ["groq", "gemini", "openrouter", "nim"],
      has_usable_model: true,
    },
    [],
  );
  await page.goto("/profile");
  await expect(page.getByTestId("order-admin-banner")).toHaveText(
    "Using models provided by your admin",
  );
  await expect(page.getByTestId("order-admin-default")).toBeVisible();
  await expect(page.getByTestId("order-empty")).toHaveCount(0);
  await expect(page.getByTestId("order-unusable")).toHaveCount(0);
});

test("an unusable model state is shown when the server says so", async ({ page }) => {
  await mockShell(page);
  await mockOrder(page, { ...UNPAID, has_usable_model: false, entries: [] }, ["gemini"]);
  await page.goto("/profile");
  await expect(page.getByTestId("order-unusable")).toBeVisible();
});

test("a save the server rejects shows the server's message", async ({ page }) => {
  await mockShell(page);
  await mockOrder(page, UNPAID);
  await page.route("**/api/v1/providers/me/order", (route) =>
    route.request().method() === "PUT"
      ? route.fulfill({
          status: 422,
          json: {
            detail: "Add a key for that provider before using it in your model order.",
            code: "provider_not_selectable",
            correlation_id: "c1",
          },
        })
      : route.fulfill({ json: UNPAID }),
  );
  await page.goto("/profile");
  await page.getByTestId("order-save").click();
  await expect(page.getByTestId("order-notice")).toContainText("Add a key for that provider");
});

test("llm_not_configured shows add-a-key link", async ({ page }) => {
  await mockShell(page, [
    {
      id: "t1",
      track_type: "role",
      subject: "Backend Engineer",
      company: null,
      status: "active",
      brief_status: "ready",
      recovery: null,
      created_at: "2026-11-03T00:00:00Z",
      brief_version: 1,
    },
  ]);
  await mockOrder(page, UNPAID);
  await page.route("**/api/v1/vault/items", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/tracks/t1/open-session", (route) =>
    route.fulfill({ json: { session: null } }),
  );
  await page.route("**/api/v1/tracks/t1/weaknesses", (route) =>
    route.fulfill({
      json: { track_id: "t1", has_data: false, weak: [], improving: [], mastered: [], top_weak: [], recommended_practice: [] },
    }),
  );
  await page.route("**/api/v1/tracks/t1/progression", (route) =>
    route.fulfill({ json: { track_id: "t1", strict_completed: 0, guided_state: "LOCKED" } }),
  );
  await page.route("**/api/v1/tracks/t1/sessions", (route) =>
    route.fulfill({
      status: 409,
      json: {
        detail: "No AI model is configured for your account. Add a key in Profile → AI providers.",
        code: "llm_not_configured",
        correlation_id: "c2",
      },
    }),
  );

  await page.goto("/");
  await page.getByRole("button", { name: "Start Interview", exact: true }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Start interview" }).click();

  await expect(page.getByTestId("start-error")).toContainText("No AI model is configured");
  await expect(page.getByTestId("start-add-key")).toBeVisible();
  await expect(page.getByRole("button", { name: "Try again" })).toHaveCount(0);
  await page.getByTestId("start-add-key").click();
  await expect(page).toHaveURL(/\/profile#ai-providers$/);
  await expect(page.getByTestId("byok-section")).toBeInViewport();
});

test("needs_key track shows Add a key instead of Retry", async ({ page }) => {
  await mockShell(page, [
    {
      id: "t-key",
      track_type: "role",
      subject: "Stalled Track",
      company: null,
      status: "active",
      brief_status: "needs_key",
      graph_status: "none",
      recovery: "add_key",
      created_at: "2026-11-03T00:00:00Z",
    },
    {
      id: "t-failed",
      track_type: "role",
      subject: "Failed Track",
      company: null,
      status: "active",
      brief_status: "failed",
      graph_status: "none",
      recovery: "retry",
      created_at: "2026-11-02T00:00:00Z",
    },
  ]);
  await mockOrder(page, UNPAID);
  await page.goto("/tracks");

  await expect(page.getByTestId("track-needs-key")).toHaveCount(1);
  await expect(page.getByTestId("track-add-key")).toHaveText("Add a key in Profile");
  await expect(page.getByRole("button", { name: "Retry Brief" })).toHaveCount(1); // the failed one only
  await page.getByTestId("track-add-key").click();
  await expect(page).toHaveURL(/\/profile#ai-providers$/);
});

test("a ready brief with a blocked graph uses the server's recovery action", async ({ page }) => {
  await mockShell(page, [{
    id: "t-graph",
    track_type: "role",
    subject: "Backend Intern",
    company: null,
    status: "active",
    brief_status: "ready",
    graph_status: "needs_key",
    recovery: "add_key",
    created_at: "2026-11-03T00:00:00Z",
  }]);
  await page.goto("/");
  const recent = page.getByRole("region", { name: "Recent tracks" });
  await expect(recent.getByRole("link", { name: "Add a key" })).toHaveAttribute(
    "href", "/profile#ai-providers",
  );
  await expect(page.getByRole("button", { name: "Start Interview" })).toHaveCount(0);
  await recent.getByRole("link", { name: "View All" }).click();
  const card = page.getByRole("article").filter({ hasText: "Backend Intern" });
  await expect(card.getByTestId("track-add-key")).toBeVisible();
  await expect(card.getByRole("button", { name: "Backend Intern" })).toBeDisabled();
  await expect(card.getByRole("button", { name: "Start Interview" })).toHaveCount(0);
});

test("a needs_key report explains it and links to Profile", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/sessions/s1/report", (route) =>
    route.fulfill({
      json: {
        id: "r1",
        session_id: "s1",
        status: "needs_key",
        content: {
          report_version: 1,
          session_mode: "strict",
          summary_overview: "Based on saved evaluations.",
          coverage_status: "PARTIAL",
          question_assessments: [],
          competency_assessments: [],
          strengths: [],
          improvement_areas: [],
          unassessed_topics: [],
          recommendations: [],
        },
        overall_score: 50,
        performance_level: "Developing",
        questions_attempted: 1,
        max_turns: 15,
        created_at: "2026-12-01T00:00:00Z",
      },
    }),
  );
  await page.route("**/api/v1/sessions/s1/summary", (route) => route.fulfill({ status: 404, json: { detail: "no" } }));
  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByTestId("report-needs-key")).toContainText("no AI model is configured");
  await expect(page.getByTestId("report-add-key")).toBeVisible();
});

test("model order is readable in dark mode", async ({ page }) => {
  await page.addInitScript(() => localStorage.setItem("ic-theme", "dark"));
  await mockShell(page);
  await mockOrder(page, UNPAID);
  await page.goto("/profile");
  await expect(page.locator("html")).toHaveClass(/\bdark\b/);
  const row = page.getByTestId("order-row").first();
  const colors = await row.evaluate((el) => {
    const probe = document.createElement("span");
    probe.style.cssText = "background:var(--color-surface);color:var(--color-ink)";
    el.append(probe);
    const { backgroundColor: surface, color: ink } = getComputedStyle(probe);
    probe.remove();
    return { surface, ink };
  });
  const input = page.getByTestId("order-model-0");
  await expect(row).toHaveCSS("background-color", colors.surface);
  await expect(input).toHaveCSS("background-color", colors.surface);
  await expect(input).toHaveCSS("color", colors.ink);
  // Assert readability even when the design system changes palette.
  function luminance(rgb: string) {
    const [r, g, b] = rgb.match(/\d+/g)!.map((n) => {
      const c = Number(n) / 255;
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  expect((luminance(colors.ink) + 0.05) / (luminance(colors.surface) + 0.05)).toBeGreaterThanOrEqual(4.5);
});
