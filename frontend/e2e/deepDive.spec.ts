import { expect, test, type Page } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

const ASSESSMENTS = {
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

const SHOW = {
  prompt: "show",
  active_run: null,
};

const ACTIVE = {
  prompt: "hidden",
  active_run: {
    run_id: "r1",
    progress: { done: 1, total: 5 },
    current_item_title: "Robot",
  },
};

async function mockShell(page: Page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/auth/refresh", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/v1/tracks", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({ json: ASSESSMENTS }),
  );
  await page.route("**/api/v1/me/open-sessions", (route) => route.fulfill({ json: [] }));
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({ json: {} }),
  );
  await page.route("**/api/v1/me/profile-review", (route) =>
    route.fulfill({ status: 404, json: { detail: "missing" } }),
  );
}

test("prompt shows and Start opens deep-dive chat", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({ json: SHOW }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/start", (route) =>
    route.fulfill({
      json: { run_id: "r1", conversation_id: "c1", first_message: "On Robot, which parts?" },
    }),
  );
  await page.route("**/api/v1/onboarding/state", (route) =>
    route.fulfill({
      json: {
        messages: [{ role: "assistant", content: "On Robot, which parts?" }],
        vault_items: [],
        onboarding_complete: true,
        phase: "profile",
        conversation_mode: "deep_dive",
        preparation_preferences: {},
      },
    }),
  );
  await page.goto("/");
  await expect(page.getByTestId("deep-dive-prompt")).toContainText("Tell us more about your work");
  await page.getByTestId("deep-dive-start").click();
  await expect(page).toHaveURL(/\/onboarding/);
});

test("Not now hides card permanently", async ({ page }) => {
  await mockShell(page);
  let hidden = false;
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({ json: hidden ? { prompt: "hidden", active_run: null } : SHOW }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/dismiss-prompt", (route) => {
    hidden = true;
    return route.fulfill({ json: { prompt: "hidden", active_run: null } });
  });
  await page.goto("/");
  await page.getByTestId("deep-dive-dismiss").click();
  await expect(page.getByTestId("deep-dive-prompt")).toHaveCount(0);
});

test("progress header updates after reply", async ({ page }) => {
  await mockShell(page);
  let step = 0;
  await page.route("**/api/v1/onboarding/state", (route) =>
    route.fulfill({
      json: {
        messages: [
          { role: "assistant", content: "On Robot, which parts?" },
          { role: "user", content: "I built the planner" },
        ].slice(0, step === 0 ? 1 : 2),
        vault_items: [],
        onboarding_complete: true,
        phase: "profile",
        conversation_mode: "deep_dive",
        preparation_preferences: {},
      },
    }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({
      json: {
        prompt: "hidden",
        active_run: {
          run_id: "r1",
          progress: { done: step, total: 5 },
          current_item_title: step === 0 ? "Robot" : "Parser",
        },
      },
    }),
  );
  await page.route("**/api/v1/onboarding/chat", (route) => {
    step = 1;
    return route.fulfill({
      json: {
        reply: "On Parser, what changed?",
        items_created: [],
        items_updated: [],
        onboarding_complete: true,
        phase: "profile",
        conversation_mode: "deep_dive",
      },
    });
  });
  await page.goto("/onboarding");
  await expect(page.getByTestId("deep-dive-progress")).toContainText("Project 1 of 5: Robot");
  await page.getByTestId("onboarding-chat-input").fill("I built the planner");
  await page.getByTestId("onboarding-chat-send").click();
  await expect(page.getByTestId("deep-dive-progress")).toContainText("Project 2 of 5: Parser");
});

test("Skip deep-dive returns to dashboard and hides card", async ({ page }) => {
  await mockShell(page);
  let skipped = false;
  await page.route("**/api/v1/onboarding/state", (route) =>
    route.fulfill({
      json: {
        messages: [{ role: "assistant", content: "On Robot, which parts?" }],
        vault_items: [],
        onboarding_complete: true,
        phase: "profile",
        conversation_mode: "deep_dive",
        preparation_preferences: {},
      },
    }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({
      json: skipped ? { prompt: "hidden", active_run: null } : ACTIVE,
    }),
  );
  await page.route("**/api/v1/onboarding/deep-dive/skip", (route) => {
    skipped = true;
    return route.fulfill({ json: { prompt: "hidden", active_run: null } });
  });
  await page.goto("/onboarding");
  await page.getByTestId("deep-dive-skip").click();
  await expect(page).toHaveURL("/");
  await expect(page.getByTestId("deep-dive-prompt")).toHaveCount(0);
});

test("continue card shown for active run", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/onboarding/deep-dive/status", (route) =>
    route.fulfill({ json: { ...ACTIVE, prompt: "show" } }),
  );
  await page.goto("/");
  await expect(page.getByTestId("deep-dive-start")).toHaveText("Continue");
});
