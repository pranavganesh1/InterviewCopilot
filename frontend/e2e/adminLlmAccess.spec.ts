import { expect, test, type Page } from "@playwright/test";

const ADMIN = {
  id: "admin1",
  email: "admin@example.com",
  name: "Admin",
  picture_url: null,
  is_admin: true,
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

async function mockShell(page: Page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: ADMIN }));
  await page.route("**/api/v1/auth/logout", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/open-sessions", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({ json: EMPTY_ASSESSMENTS }),
  );
  await page.route("**/api/v1/admin/incidents/summary", (route) =>
    route.fulfill({ json: { open: 0, exhausted: 0, by_module: {} } }),
  );
  await page.route("**/api/v1/admin/insights/users/*/mastery", (route) =>
    route.fulfill({ json: [] }),
  );
}

function detail(user: Record<string, unknown>) {
  return {
    user: {
      id: "u2",
      email: "student@example.com",
      name: "Student",
      is_admin: false,
      is_paid: false,
      onboarding_access: "default",
      may_use_admin_keys: false,
      onboarding_uses_admin_keys: true,
      ...user,
    },
    llm: { calls: 0, tokens: 0, estimated_cost_usd: 0 },
    tracks: [],
    sessions: [],
    reports: [],
  };
}

test("admin can mark a user paid and block onboarding", async ({ page }) => {
  await mockShell(page);
  let current = detail({});
  const patches: unknown[] = [];
  await page.route("**/api/v1/admin/users/u2", async (route) => {
    if (route.request().method() === "PATCH") {
      const body = route.request().postDataJSON() as Record<string, unknown>;
      patches.push(body);
      current = detail({
        is_paid: body.is_paid ?? current.user.is_paid,
        onboarding_access: body.onboarding_access ?? current.user.onboarding_access,
      });
    }
    return route.fulfill({ json: current });
  });

  await page.goto("/admin/users/u2");
  await expect(page.getByTestId("user-access-panel")).toBeVisible();
  await expect(page.getByTestId("user-paid-switch")).not.toBeChecked();

  await page.getByTestId("user-paid-switch").click();
  await expect(page.getByTestId("user-paid-switch")).toBeChecked();
  await page.getByTestId("user-onboarding-access").selectOption("blocked");
  await expect(page.getByTestId("user-onboarding-access")).toHaveValue("blocked");
  expect(patches).toEqual([{ is_paid: true }, { onboarding_access: "blocked" }]);
});

test("admin user rows hide access controls", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/users/admin2", (route) =>
    route.fulfill({
      json: { ...detail({ id: "admin2", email: "boss@example.com", is_admin: true }) },
    }),
  );
  await page.goto("/admin/users/admin2");
  await expect(page.getByRole("heading", { name: "Student" })).toBeVisible();
  await expect(page.getByTestId("user-access-panel")).toHaveCount(0);
  await expect(page.getByTestId("user-paid-switch")).toHaveCount(0);
  await expect(page.getByTestId("admin-user-superuser")).toBeVisible();
});

test("a rejected access change shows the server's message", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/admin/users/u2", (route) =>
    route.request().method() === "PATCH"
      ? route.fulfill({
          status: 422,
          json: { detail: "Admin accounts cannot be restricted.", code: "admin_not_restrictable", correlation_id: "c" },
        })
      : route.fulfill({ json: detail({}) }),
  );
  await page.goto("/admin/users/u2");
  await page.getByTestId("user-paid-switch").click();
  await expect(page.getByTestId("user-access-error")).toContainText("cannot be restricted");
});

test("admin providers page: free onboarding switch, admin order and embedding model", async ({
  page,
}) => {
  await mockShell(page);
  let settings = { free_onboarding_enabled: true };
  let order = {
    entries: [{ provider: "gemini", model: "gemini-flash-latest", enabled: true }],
    embedding: { provider: "gemini", model: "text-embedding-004" },
    embedding_options: [
      { provider: "gemini", model: "text-embedding-004" },
      { provider: "local", model: "nomic-embed-text" },
    ],
    reindex: { status: "idle", target: null, stored: 0, attempts: 0, error: null, updated_at: null },
  };
  let saved: unknown;
  await page.route("**/api/v1/admin/providers", (route) =>
    route.fulfill({
      json: {
        credentials: [
          { provider: "gemini", key_hint: "9876", base_url: null, model_alias: null, enabled: true, created_at: null, updated_at: "x" },
        ],
        configurable_providers: ["groq", "gemini", "openrouter", "nim", "local"],
      },
    }),
  );
  await page.route("**/api/v1/admin/settings/llm", (route) => {
    if (route.request().method() === "PUT") settings = route.request().postDataJSON();
    return route.fulfill({ json: settings });
  });
  await page.route("**/api/v1/admin/providers/order", (route) => {
    if (route.request().method() === "PUT") {
      saved = route.request().postDataJSON();
      const body = saved as { entries: typeof order.entries; embedding: typeof order.embedding };
      order = {
        ...order,
        entries: body.entries,
        embedding: body.embedding,
        reindex: { status: "pending", target: "local/nomic-embed-text", stored: 0, attempts: 0, error: null, updated_at: "now" },
      };
    }
    return route.fulfill({ json: order });
  });
  let reindexStarted = false;
  await page.route("**/api/v1/admin/providers/reindex", (route) => {
    reindexStarted = true;
    return route.fulfill({ json: order.reindex });
  });

  await page.goto("/admin/providers");
  await expect(page.getByText("Free onboarding on admin keys")).toBeVisible();
  await expect(page.getByTestId("free-onboarding-switch")).toBeChecked();
  await page.getByTestId("free-onboarding-switch").click();
  await expect(page.getByTestId("free-onboarding-switch")).not.toBeChecked();
  expect(settings).toEqual({ free_onboarding_enabled: false });

  await expect(page.getByTestId("model-order-admin")).toBeVisible();
  await expect(page.getByTestId("order-admin-banner")).toHaveCount(0); // the banner is for users
  await page.getByTestId("admin-embedding").selectOption("local/nomic-embed-text");
  await page.getByTestId("order-save").click();
  await expect(page.getByTestId("order-notice")).toHaveText("Model order saved.");
  expect((saved as { embedding: unknown }).embedding).toEqual({
    provider: "local",
    model: "nomic-embed-text",
  });
  await expect(page.getByTestId("admin-reindex-status")).toContainText("pending");
  await page.getByTestId("admin-reindex-start").click();
  await expect.poll(() => reindexStarted).toBe(true);
});

test("admin saves a local server with a base URL and no key", async ({ page }) => {
  await mockShell(page);
  const saved: unknown[] = [];
  const stored: unknown[] = [];
  await page.route("**/api/v1/admin/providers", (route) =>
    route.fulfill({
      json: { credentials: stored, configurable_providers: ["groq", "gemini", "openrouter", "nim", "local"] },
    }),
  );
  await page.route("**/api/v1/admin/settings/llm", (route) =>
    route.fulfill({ json: { free_onboarding_enabled: true } }),
  );
  await page.route("**/api/v1/admin/providers/order", (route) =>
    route.fulfill({
      json: {
        entries: [],
        embedding: { provider: "gemini", model: "text-embedding-004" },
        embedding_options: [{ provider: "gemini", model: "text-embedding-004" }],
        reindex: { status: "idle", target: null, stored: 0, attempts: 0, error: null, updated_at: null },
      },
    }),
  );
  await page.route("**/api/v1/admin/providers/local", (route) => {
    saved.push(route.request().postDataJSON());
    const credential = { provider: "local", key_hint: "", base_url: "http://host.docker.internal:11434/v1", model_alias: null, enabled: true, created_at: null, updated_at: "x" };
    stored.push(credential);
    return route.fulfill({ json: credential });
  });
  await page.goto("/admin/providers");
  await page.getByTestId("provider-save-local").click();
  await expect(page.getByTestId("provider-notice-local")).toHaveText("Enter the base URL of your server.");
  await page.getByTestId("provider-base-url-input-local").fill("http://host.docker.internal:11434/v1");
  await page.getByTestId("provider-save-local").click();
  await expect(page.getByTestId("provider-base-url-local")).toContainText("host.docker.internal");
  expect(saved).toEqual([{ base_url: "http://host.docker.internal:11434/v1", enabled: true }]);
});
