import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

const TRACK = {
  id: "t1",
  track_type: "topic",
  subject: "Graphs",
  company: null,
  status: "active",
  created_at: "2026-11-01T00:00:00Z",
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/me/assessments", (route) =>
    route.fulfill({
      json: {
        dashboard: {
          completed_interviews: 1,
          average_score: 70,
          total_questions_attempted: 2,
          strongest_skills: [],
          skills_needing_improvement: ["recursion"],
          recommended_topics: [],
        },
        assessments: [],
      },
    }),
  );
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/tracks**", (route) => {
    if (route.request().url().includes("/weaknesses")) {
      return route.fulfill({
        json: {
          track_id: "t1",
          has_data: true,
          weak: [{ concept: "recursion", status: "weak", last_coverage: "partial" }],
          improving: [],
          mastered: [],
          top_weak: [{ concept: "recursion", status: "weak", last_coverage: "partial" }],
          recommended_practice: [
            {
              concept: "recursion",
              status: "weak",
              study_topics: ["base cases"],
              practice_themes: ["trace a recursive call"],
            },
          ],
        },
      });
    }
    if (route.request().url().includes("/progression")) {
      return route.fulfill({
        json: { track_id: "t1", strict_completed: 1, guided_state: "LOCKED" },
      });
    }
    if (route.request().url().includes("/open-session")) {
      return route.fulfill({ json: { session: null } });
    }
    return route.fulfill({ json: [TRACK] });
  });
  await page.route("**/api/v1/vault/items", (route) =>
    route.fulfill({
      json: [
        {
          id: "v1",
          category: "project",
          title: "Campus app",
          details: { stack: "FastAPI" },
        },
      ],
    }),
  );
});

test("start popup toggles enable and disable correctly", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start Interview" }).click();
  await expect(page.getByText("Use my resume and projects")).toBeVisible();
  await expect(page.getByLabel("Use my resume and projects")).toBeChecked();
  await expect(page.getByLabel("Focus on weak areas")).not.toBeDisabled();
  await page.getByLabel("Focus on weak areas").check();
  await expect(page.getByLabel("Focus on weak areas")).toBeChecked();
});

test("interview shows probe chip", async ({ page }) => {
  await page.route("**/api/v1/sessions/s1", (route) =>
    route.fulfill({
      json: {
        session: {
          id: "s1",
          track_id: "t1",
          mode: "strict",
          status: "in_progress",
          max_turns: 15,
          duration_minutes: 60,
          created_at: "2026-11-10T10:00:00Z",
        },
        turns: [
          {
            turn_index: 1,
            question_area: "Hashmaps",
            question: "You mentioned using a hash map. What is the lookup cost?",
            question_type: "conceptual",
            origin: "answer_probe",
            probe_label: "Follow-up on your answer",
            answer: null,
          },
        ],
      },
    }),
  );
  await page.goto("/tracks/t1/interview/s1");
  await expect(page.getByText("Follow-up on your answer")).toBeVisible();
});

test("report diagnostics render and Practice weak areas opens popup", async ({ page }) => {
  await page.route("**/api/v1/sessions/s1/report", (route) =>
    route.fulfill({
      json: {
        id: "r1",
        session_id: "s1",
        created_at: "2026-11-10T11:00:00Z",
        overall_score: 63,
        performance_level: "Developing",
        questions_attempted: 2,
        content: {
          report_version: 1,
          session_mode: "strict",
          summary_overview: "Solid start.",
          coverage_status: "PARTIAL",
          question_assessments: [
            {
              turn_index: 1, assessed: true, coverage: "good", score: 75,
              question: "How would you count repeated events?",
              answer: "Use a hash map keyed by event ID and increment each count.",
              evidence_excerpt: "increment each count",
              observation: "You identified the key and the update operation.",
            },
            {
              turn_index: 2, assessed: true, coverage: "partial", score: 50,
              question: "How would you compute a tree’s height recursively?",
              answer: "Take one plus the larger height of the two subtrees.",
              evidence_excerpt: "one plus the larger height",
              observation: "Explain what the function returns for an empty subtree.",
            },
          ],
          competency_assessments: [
            { competency_name: "Recursion", assessment_status: "assessed", level: "Developing",
              observation: "The recursive step is clear. Add the base case.", confidence: "medium" },
          ],
          strengths: ["Clear structure"],
          improvement_areas: ["Recursion"],
          unassessed_topics: [],
          recommendations: ["Practice base cases"],
          diagnostics: {
            independent_retests: ["hashmaps"],
            identified_weaknesses: [
              {
                concept: "recursion",
                status: "weak",
                evidence: [{ turn_index: 2, coverage: "partial" }],
                missing_concepts: ["base cases"],
              },
            ],
            strengths: [{ concept: "hashmaps", last_coverage: "good", trend: ["good"] }],
            area_score_history: [
              { session_id: "s0", areas: { recursion: 40, hashmaps: 75 } },
              { session_id: "s1", areas: { recursion: 55, hashmaps: 80 } },
            ],
            recommended_practice: [
              {
                concept: "recursion",
                status: "weak",
                study_topics: ["base cases"],
                practice_themes: ["trace calls"],
              },
            ],
          },
        },
      },
    }),
  );
  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByRole("heading", { name: "Independent retests" })).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("report.png"), fullPage: true });
  await expect(page.getByRole("heading", { name: "Your diagnostic" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Progress over time" })).toBeVisible();
  const chart = page.getByRole("img", { name: "Progress over time by area" });
  await expect(chart).toBeVisible();
  await chart.locator("circle").first().focus();
  await page.getByRole("button", { name: "Practice weak areas" }).first().click();
  await expect(page.getByLabel("Focus on weak areas")).toBeChecked();
});

test("track page weak areas card and 375px layout", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 700 });
  await page.route("**/api/v1/tracks/t1", (route) =>
    route.fulfill({
      json: {
        track: TRACK,
        brief: {
          version: 1,
          content: {
            summary: "Graphs basics",
            competencies: [],
            question_areas: [],
            preparation_plan: [],
            candidate_angle_notes: "",
            question_bank: [],
          },
        },
      },
    }),
  );
  await page.goto("/tracks/t1");
  await expect(page.getByRole("heading", { name: "Weak areas" })).toBeVisible();
  await expect(page.getByText("recursion")).toBeVisible();
  const fits = await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1,
  );
  expect(fits).toBe(true);
});

test("dashboard progress shows weak area count", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Weak areas")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Interview Progress" })).toBeVisible();
});

test("revise a brief by keyboard on mobile", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  let version = 1;
  let summary = "Graph traversal";
  let focus = "";
  await page.route("**/api/v1/tracks/t1", (route) =>
    route.fulfill({ json: { track: TRACK, brief: { version, content: {
      summary, candidate_angle_notes: focus, competencies: [], question_areas: [],
      preparation_plan: [], question_bank: [],
    } } } }),
  );
  await page.route("**/api/v1/tracks/t1/brief", async (route) => {
    expect(route.request().method()).toBe("PATCH");
    const body = route.request().postDataJSON();
    expect(body.version).toBe(1);
    version++;
    summary = body.summary;
    focus = body.candidate_angle_notes;
    await route.fulfill({ json: { version } });
  });
  await page.goto("/tracks/t1");
  const edit = page.getByRole("button", { name: "Edit brief" });
  await edit.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("textbox", { name: "Summary" })).toBeFocused();
  await page.keyboard.press("ControlOrMeta+A");
  await page.keyboard.type("Graph search in routing");
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Practice focus")).toBeFocused();
  await page.keyboard.type("Explain shortest paths");
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: test.info().outputPath("brief.png"), fullPage: true });
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.getByText("Interview Brief · v2")).toBeVisible();
  await expect(page.getByText("Graph search in routing")).toBeVisible();
  await expect(page.getByText(/Explain shortest paths/)).toBeVisible();
});

test("download private practice data from the mobile profile", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.route("**/api/v1/providers/me**", (route) => route.fulfill({ status: 404, json: {} }));
  await page.route("**/api/v1/auth/me/export", (route) =>
    route.fulfill({ json: { version: 1, profile: { name: USER.name } } }),
  );
  await page.goto("/profile");
  const button = page.getByRole("button", { name: "Download practice data" });
  await button.focus();
  const pending = page.waitForEvent("download");
  await page.keyboard.press("Enter");
  const download = await pending;
  expect(download.suggestedFilename()).toBe("practice.json");
  expect(await download.failure()).toBeNull();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  await page.screenshot({ path: test.info().outputPath("profile.png"), fullPage: true });
});

test("a changed account cannot see the prior assessment while loading", async ({ page }) => {
  let switched = false;
  await page.route("**/api/v1/auth/me", async (route) => {
    if (route.request().method() === "PATCH") switched = true;
    await route.fulfill({ json: switched ? { ...USER, id: "u2", name: "Second account" } : USER });
  });
  await page.goto("/profile");
  await expect(page.getByText("recursion", { exact: true })).toBeVisible();
  let release!: () => void;
  const gate = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/v1/me/assessments", async (route) => {
    await gate;
    await route.fulfill({ json: { dashboard: null, assessments: [] } });
  });
  try {
    await page.getByRole("button", { name: "Edit profile" }).click();
    await page.getByRole("button", { name: "Save profile" }).click();
    await expect(page.getByRole("heading", { name: "Second account" })).toBeVisible();
    await expect(page.getByText("Loading assessments…")).toBeVisible();
    await expect(page.getByText("recursion", { exact: true })).toHaveCount(0);
  } finally {
    release();
  }
});

test("an account change cancels an in-flight download", async ({ page }) => {
  let changed = false;
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ json: changed ? { ...USER, id: "u2", name: "Second account" } : USER }));
  let release!: () => void;
  const waiting = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/v1/auth/me/export", async (route) => {
    await waiting;
    await route.fulfill({ json: { profile: USER } });
  });
  const downloads: string[] = [];
  page.on("download", (file) => downloads.push(file.suggestedFilename()));
  await page.goto("/profile");
  const started = page.waitForRequest("**/api/v1/auth/me/export");
  const cancelled = page.waitForEvent("requestfailed", (req) => req.url().endsWith("/auth/me/export"));
  await page.getByRole("button", { name: "Download practice data" }).click();
  expect((await started).headers()["x-expected-account"]).toBe(USER.id);
  changed = true;
  await page.evaluate(() => {
    const tab = new BroadcastChannel("ic-account");
    tab.postMessage("u2");
    tab.close();
  });
  try {
    await expect(page.getByRole("heading", { name: "Second account" })).toBeVisible();
    await cancelled;
  } finally {
    release();
  }
  expect(downloads).toEqual([]);
});
