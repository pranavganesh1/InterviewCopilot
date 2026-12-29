import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

const FINAL = {
  completed: false,
  evaluation: { coverage: "partial", strengths: ["Clear structure"], gaps: ["No examples"] },
  turn: {
    turn_index: 2,
    question_area: "Hashmaps",
    question: "How would you resolve one?",
    answer: null,
    evaluation: null,
  },
};

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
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
  await page.route("**/api/v1/tracks/*/weaknesses", (route) =>
    route.fulfill({ json: { weak: [], improving: [], mastered: [], top_weak: [] } }),
  );
});

function sessionRoute(
  page: import("@playwright/test").Page,
  turns: Array<Record<string, unknown>>,
) {
  return page.route("**/api/v1/sessions/s1", (route) => {
    if (route.request().url().includes("/turns")) return route.fallback();
    return route.fulfill({
      json: {
        session: { id: "s1", track_id: "t1", mode: "strict", status: "in_progress" },
        turns,
      },
    });
  });
}

test("question types out then final state", async ({ page }) => {
  const turns = [
    {
      turn_index: 1,
      question_area: "Hashmaps",
      question: "Explain hash collisions.",
      answer: null as string | null,
      evaluation: null as Record<string, unknown> | null,
    },
  ];
  await sessionRoute(page, turns);
  await page.route("**/api/v1/config/public", (route) =>
    route.fulfill({ json: { streaming: true } }),
  );
  await page.route("**/api/v1/sessions/s1/turns/stream", (route) => {
    turns[0].answer = "Buckets store multiple entries...";
    turns[0].evaluation = FINAL.evaluation;
    return route.fulfill({
      headers: { "content-type": "text/event-stream" },
      body: [
        'event: status\ndata: {"state":"thinking"}\n\n',
        'event: token\ndata: {"t":"How would"}\n\n',
        'event: token\ndata: {"t":" you resolve one?"}\n\n',
        `event: final\ndata: ${JSON.stringify(FINAL)}\n\n`,
      ].join(""),
    });
  });
  await page.goto("/tracks/t1/interview/s1");
  await page.fill("textarea", "Buckets store multiple entries...");
  await page.getByTestId("submit-answer").click();
  await expect(page.getByTestId("streaming-text")).toContainText("How would you resolve one?");
  await expect(page.getByTestId("evaluation-feedback")).toBeVisible();
});

test("falls back to POST on stream failure", async ({ page }) => {
  const attempts: number[] = [];
  const turns = [
    {
      turn_index: 1,
      question_area: "Hashmaps",
      question: "Explain hash collisions.",
      answer: null as string | null,
      evaluation: null,
    },
  ];
  await sessionRoute(page, turns);
  await page.route("**/api/v1/config/public", (route) =>
    route.fulfill({ json: { streaming: true } }),
  );
  await page.route("**/api/v1/sessions/s1/turns/stream", (route) => {
    attempts.push(route.request().postDataJSON().expected_turn_index);
    return route.fulfill({ status: 500, body: "" });
  });
  await page.route("**/api/v1/sessions/s1/turns", (route) => {
    attempts.push(route.request().postDataJSON().expected_turn_index);
    turns[0].answer = "Buckets store multiple entries...";
    turns[0].evaluation = FINAL.evaluation;
    return route.fulfill({ json: FINAL });
  });
  await page.goto("/tracks/t1/interview/s1");
  await page.fill("textarea", "Buckets store multiple entries...");
  await page.getByTestId("submit-answer").click();
  await expect(page.getByTestId("evaluation-feedback")).toBeVisible();
  await expect(page.getByTestId("streaming-text")).toHaveCount(0);
  expect(attempts).toEqual([1, 1]);
});
