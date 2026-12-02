import { expect, test, type Page, type Route } from "@playwright/test";

/**
 * Provider/BYOK UI flows. All provider APIs are mocked — no real keys, no
 * network calls to providers. Verifies that only masked fields reach the DOM.
 */

const ADMIN = {
  id: "u1",
  email: "admin@example.com",
  name: "Admin",
  picture_url: null,
  is_admin: true,
};

const USER = { ...ADMIN, is_admin: false, email: "student@example.com" };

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

const credential = (provider: string, hint = "9876") => ({
  provider,
  key_hint: hint,
  base_url: null,
  model_alias: null,
  enabled: true,
  created_at: "2026-11-30T00:00:00Z",
  updated_at: "2026-11-30T00:00:00Z",
});

type Credential = ReturnType<typeof credential>;

const USER_PROVIDERS = ["groq", "gemini", "openrouter", "nim"];
const ADMIN_PROVIDERS = [...USER_PROVIDERS, "local"];

/** Order, settings and reindex endpoints the provider pages also load. */
function orderResponse(pathname: string, method: string) {
  if (pathname.endsWith("/order") && method === "GET") {
    const admin = pathname.startsWith("/admin");
    return admin
      ? {
          entries: [],
          embedding: { provider: "gemini", model: "text-embedding-004" },
          embedding_options: [{ provider: "gemini", model: "text-embedding-004" }],
          reindex: { status: "idle", target: null, stored: 0, attempts: 0, error: null, updated_at: null },
        }
      : {
          entries: [],
          uses_admin_default: true,
          can_use_admin: false,
          selectable_providers: [],
          has_usable_model: false,
        };
  }
  if (pathname.endsWith("/settings/llm")) return { free_onboarding_enabled: true };
  return undefined;
}

function providerHandler(store: Record<string, Credential>, testOk = true) {
  return async (route: Route) => {
    const request = route.request();
    const method = request.method();
    const pathname = new URL(request.url()).pathname.replace("/api/v1", "");
    const parts = pathname.split("/").filter(Boolean);

    const order = orderResponse(pathname, method);
    if (order) return route.fulfill({ json: order });
    if (method === "GET") {
      return route.fulfill({
        json: {
          credentials: Object.values(store),
          configurable_providers: pathname.startsWith("/admin")
            ? ADMIN_PROVIDERS
            : USER_PROVIDERS,
        },
      });
    }
    if (method === "POST" && parts.at(-1) === "test") {
      const provider = parts.at(-2) ?? "";
      return route.fulfill({
        json: testOk
          ? { provider, ok: true, error_label: null }
          : { provider, ok: false, error_label: "AuthenticationError" },
      });
    }
    const provider = parts.at(-1) ?? "";
    if (method === "PUT") {
      const body = request.postDataJSON() as {
        api_key?: string;
        base_url?: string;
        enabled?: boolean;
      };
      const saved = {
        ...credential(provider, (body.api_key ?? "").slice(-4)),
        base_url: body.base_url ?? null,
      };
      store[provider] = saved;
      return route.fulfill({ json: saved });
    }
    if (method === "DELETE") {
      delete store[provider];
      return route.fulfill({ json: { status: "deleted" } });
    }
    return route.fulfill({
      status: 404,
      json: {
        detail: "Not Found",
        code: "not_found",
        correlation_id: "00000000-0000-0000-0000-000000000000",
      },
    });
  };
}

async function mockShell(page: Page, admin: boolean) {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ json: admin ? ADMIN : USER }),
  );
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({ json: EMPTY_ASSESSMENTS }),
  );
}

const notFound = (route: Route) =>
  route.fulfill({
    status: 404,
    json: {
      detail: "Not Found",
      code: "not_found",
      correlation_id: "00000000-0000-0000-0000-000000000000",
    },
  });

test.beforeEach(async ({ page }) => {
  await mockShell(page, true);
  await page.route(
    "**/api/v1/admin/providers**",
    providerHandler({ groq: credential("groq", "1234") }),
  );
  await page.route("**/api/v1/providers/me**", providerHandler({}));
});

test("admin providers page lists every provider with masked key hints", async ({
  page,
}) => {
  await page.goto("/admin/providers");

  await expect(page.getByRole("heading", { name: "Admin · Providers" })).toBeVisible();
  for (const id of ["groq", "gemini", "openrouter", "nim", "local"]) {
    await expect(page.getByTestId(`provider-card-${id}`)).toBeVisible();
    await expect(page.getByTestId(`provider-api-key-${id}`)).toHaveAttribute(
      "type",
      "password",
    );
    await expect(page.getByTestId(`provider-alias-${id}`)).toHaveCount(0); // alias is no longer used
    await expect(page.getByTestId(`provider-enabled-${id}`)).toBeVisible();
    await expect(page.getByTestId(`provider-save-${id}`)).toBeVisible();
    await expect(page.getByTestId(`provider-test-${id}`)).toBeVisible();
  }
  await expect(page.getByTestId("provider-status-groq")).toHaveText("Configured");
  await expect(page.getByTestId("provider-key-hint-groq")).toContainText("…1234");
  await expect(page.getByTestId("provider-status-openrouter")).toHaveText(
    "Not configured",
  );
  await expect(page.getByTestId("provider-delete-openrouter")).toHaveCount(0);
});

test("admin can save, test and delete a key without echoing it", async ({ page }) => {
  const SECRET = "gsk_supersecret9876";
  await page.goto("/admin/providers");

  await page.getByTestId("provider-api-key-groq").fill(SECRET);
  await page.getByTestId("provider-save-groq").click();
  await expect(page.getByTestId("provider-notice-groq")).toHaveText("Key saved.");
  await expect(page.getByTestId("provider-key-hint-groq")).toContainText("…9876");
  await expect(page.getByTestId("provider-api-key-groq")).toHaveValue("");
  await expect(page.locator("body")).not.toContainText(SECRET);

  await page.getByTestId("provider-test-groq").click();
  await expect(page.getByTestId("provider-test-result-groq")).toHaveText("Connection OK");

  await page.getByTestId("provider-delete-groq").click();
  await expect(page.getByTestId("provider-status-groq")).toHaveText("Not configured");
  await expect(page.getByTestId("provider-key-hint-groq")).toHaveCount(0);
});

test("test failures show only the safe error label", async ({ page }) => {
  await page.route("**/api/v1/admin/providers**", providerHandler({}, false));
  await page.goto("/admin/providers");

  await page.getByTestId("provider-api-key-openrouter").fill("sk-or-v1-supersecret4321");
  await page.getByTestId("provider-test-openrouter").click();
  await expect(page.getByTestId("provider-test-result-openrouter")).toHaveText(
    "Connection failed (AuthenticationError)",
  );
  await expect(page.locator("body")).not.toContainText("supersecret4321");
});

test("BYOK section on profile uses user endpoints and explains precedence", async ({
  page,
}) => {
  const store: Record<string, Credential> = {};
  const calls: string[] = [];
  await page.route("**/api/v1/providers/me**", async (route) => {
    calls.push(`${route.request().method()} ${new URL(route.request().url()).pathname}`);
    return providerHandler(store)(route);
  });

  await page.goto("/profile");
  await expect(page.getByTestId("byok-section")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Bring your own key (BYOK)" }),
  ).toBeVisible();
  await expect(page.getByTestId("byok-section")).toContainText(
    "overrides the admin default",
  );
  await expect(page.getByTestId("provider-card-nim")).toBeVisible();
  // The backend decides what a user may configure: no local card for users.
  await expect(page.getByTestId("provider-card-local")).toHaveCount(0);

  await page.getByTestId("provider-api-key-nim").fill("nvapi-supersecret5555");
  await page.getByTestId("provider-save-nim").click();
  await expect(page.getByTestId("provider-key-hint-nim")).toContainText("…5555");
  await expect(page.locator("body")).not.toContainText("nvapi-supersecret5555");
  expect(calls.some((call) => call.includes("PUT /api/v1/providers/me/nim"))).toBe(true);

  await page.getByTestId("provider-test-nim").click();
  await expect(page.getByTestId("provider-test-result-nim")).toHaveText("Connection OK");
  await page.getByTestId("provider-delete-nim").click();
  await expect(page.getByTestId("provider-key-hint-nim")).toHaveCount(0);
});

test("feature flag off hides both provider surfaces", async ({ page }) => {
  await page.route("**/api/v1/admin/providers**", notFound);
  await page.route("**/api/v1/providers/me**", notFound);

  await page.goto("/admin/providers");
  await expect(page.getByRole("heading", { name: "Admin · Providers" })).toHaveCount(0);
  await expect(page.getByTestId("provider-card-groq")).toHaveCount(0);

  await page.goto("/profile");
  await expect(page.getByTestId("byok-section")).toHaveCount(0);
});

test("non-admin cannot reach the admin providers route", async ({ page }) => {
  await mockShell(page, false);
  await page.goto("/admin/providers");
  await expect(page).toHaveURL("/");
  await expect(page.getByRole("heading", { name: "Admin · Providers" })).toHaveCount(0);
});
