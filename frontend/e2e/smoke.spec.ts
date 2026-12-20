import { expect, test } from "@playwright/test";

// Smoke tests run against the built app with the backend API mocked via route
// interception — they verify frontend behavior, not backend integration.

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

test("Google sign-in starts through the frontend origin", async ({ page }) => {
  await page.route("**/api/v1/auth/me", route => route.fulfill({ status: 401, json: {} }));
  await page.route("**/api/v1/auth/refresh", route => route.fulfill({ status: 401, json: {} }));
  await page.route("**/api/v1/auth/google/url", route => route.fulfill({ body: "OAuth entry" }));
  await page.goto("/");
  const origin = new URL(page.url()).origin;
  await page.getByRole("button", { name: "Continue with Google" }).click();
  await expect(page).toHaveURL(origin + "/api/v1/auth/google/url");
});

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ json: USER }),
  );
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
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/tracks/*/weaknesses", (route) =>
    route.fulfill({
      json: {
        track_id: "t1",
        has_data: false,
        weak: [],
        improving: [],
        mastered: [],
        top_weak: [],
        recommended_practice: [],
      },
    }),
  );
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
});

test("dashboard previews API tracks and links to the full track list", async ({ page }) => {
  await page.route("**/api/v1/tracks", (route) =>
    route.fulfill({
      json: [
        {
          id: "t1",
          track_type: "role",
          subject: "Backend Engineer Intern",
          company: null,
          status: "active",
          created_at: "2026-11-03T00:00:00Z",
          brief_version: 1,
        },
      ],
    }),
  );
  await page.goto("/");
  const recent = page.getByRole("region", { name: "Recent tracks" });
  await expect(recent.getByText("Backend Engineer Intern")).toBeVisible();
  await recent.getByRole("link", { name: "View All" }).click();
  await expect(page).toHaveURL(/\/tracks$/);
  const card = page.locator("article").filter({ hasText: "Backend Engineer Intern" });
  await expect(
    card.getByRole("button", { name: "Backend Engineer Intern" }),
  ).toBeVisible();
  await expect(page.getByText(/Interview prep focused on the/i)).toBeVisible();
  await expect(card.getByText(/Questions|concepts/)).toHaveCount(0);
});

test("track detail shows the question bank (M9)", async ({ page }) => {
  await page.route("**/api/v1/tracks/t1", (route) =>
    route.fulfill({
      json: {
        track: {
          id: "t1",
          track_type: "topic",
          subject: "Data Structures & Algorithms",
          company: null,
          status: "active",
          created_at: "2026-11-03T00:00:00Z",
        },
        brief: {
          version: 1,
          content: {
            summary: "DSA basics",
            competencies: [],
            question_areas: [],
            preparation_plan: [],
            candidate_angle_notes: "",
            question_bank: [
              {
                area: "Hashmaps",
                question: "Walk through how a Python dict resolves collisions.",
                difficulty: "intermediate",
                type: "conceptual",
                expected_answer_sketch: "open addressing",
              },
              {
                area: "Big-O",
                question: "When is O(n log n) better than O(n)?",
                difficulty: "advanced",
                type: "conceptual",
                expected_answer_sketch: "constants and cache behavior",
              },
            ],
          },
        },
      },
    }),
  );
  await page.route("**/api/v1/tracks/t1/progression", (route) =>
    route.fulfill({
      json: { track_id: "t1", strict_completed: 0, guided_state: "LOCKED" },
    }),
  );

  await page.goto("/tracks/t1");
  const bank = page.getByText(/Question bank \(2 pre-validated questions\)/);
  await expect(bank).toBeVisible();
  await bank.click();
  await expect(
    page.getByText("Walk through how a Python dict resolves collisions."),
  ).toBeVisible();
  await expect(page.getByText("advanced")).toBeVisible();
});

test("interview page renders question and submits answer", async ({ page }) => {
  // Stateful mock mirroring the backend: turns live server-side, evaluations
  // are persisted onto the answered turn.
  const turns = [
    {
      turn_index: 1,
      question_area: "Hashmaps",
      question: "Explain hash collisions.",
      answer: null as string | null,
      evaluation: null as Record<string, unknown> | null,
    },
  ];
  await page.route("**/api/v1/sessions/s1", (route) =>
    route.fulfill({
      json: {
        session: { id: "s1", track_id: "t1", mode: "strict", status: "in_progress" },
        turns,
      },
    }),
  );
  await page.route("**/api/v1/sessions/s1/turns", async (route) => {
    turns[0].answer = "Buckets store multiple entries...";
    turns[0].evaluation = {
      coverage: "partial",
      strengths: ["Clear structure"],
      gaps: ["No examples"],
    };
    turns.push({
      turn_index: 2,
      question_area: "Hashmaps",
      question: "How would you resolve one?",
      answer: null,
      evaluation: null,
    });
    await route.fulfill({
      json: {
        completed: false,
        evaluation: {
          coverage: "partial",
          strengths: ["Clear structure"],
          gaps: ["No examples"],
        },
        turn: turns[1],
      },
    });
  });

  await page.goto("/tracks/t1/interview/s1");
  await expect(page.getByText("Explain hash collisions.")).toBeVisible();

  await page.fill("textarea", "Buckets store multiple entries...");
  await page.getByTestId("submit-answer").click();

  await expect(page.getByTestId("evaluation-feedback")).toBeVisible();
  await expect(page.getByText("partial")).toBeVisible();
  await expect(page.getByText("No examples")).toBeVisible();
  await expect(page.getByText("How would you resolve one?")).toHaveCount(0);

  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText("How would you resolve one?")).toBeVisible();
});

test("report page shows competencies and recommendations", async ({ page }) => {
  await page.route("**/api/v1/sessions/s1/report", (route) =>
    route.fulfill({
      json: {
        id: "r1",
        session_id: "s1",
        created_at: "2026-11-03T00:00:00Z",
        content: {
          report_version: 1,
          session_mode: "strict",
          summary_overview: "Solid fundamentals overall.",
          coverage_status: "PARTIAL",
          question_assessments: [
            {
              turn_index: 1,
              coverage: "good",
              observation: "Explained collisions well",
              evidence_excerpt: "chaining resolves",
            },
          ],
          competency_assessments: [
            {
              competency_name: "DSA",
              assessment_status: "ASSESSED",
              level: "solid",
              observation: "Good grasp",
              confidence: "MEDIUM",
            },
          ],
          strengths: ["Clear explanations"],
          improvement_areas: ["Complexity analysis"],
          unassessed_topics: ["Graphs"],
          recommendations: ["Practice Big-O estimation daily"],
        },
      },
    }),
  );

  await page.goto("/tracks/t1/report/s1");
  await expect(page.getByText("Solid fundamentals overall.")).toBeVisible();
  await expect(page.getByText("solid").first()).toBeVisible();
  await expect(page.getByText("Practice Big-O estimation daily")).toBeVisible();
  await expect(page.getByText(/Not assessed in this session/)).toBeVisible();
});
