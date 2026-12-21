import { expect, test, type Page } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

function sessionBody() {
  return {
    session: {
      id: "s1",
      track_id: "t1",
      mode: "strict",
      status: "in_progress",
      max_turns: 15,
    },
    turns: [
      {
        turn_index: 1,
        question_area: "Hashmaps",
        question: "Explain hash collisions.",
        answer: null,
        evaluation: null,
      },
    ],
  };
}

async function mockShell(page: Page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) =>
    route.fulfill({ json: { status: "ok" } }),
  );
  await page.route("**/api/v1/auth/refresh", (route) => route.fulfill({ status: 204 }));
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
  await page.route("**/api/v1/me/open-sessions", (route) =>
    route.fulfill({ json: [] }),
  );
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({ json: {} }),
  );
}

test("interview shows taking-a-moment then recovers on second response", async ({
  page,
}) => {
  await mockShell(page);
  const posts: number[] = [];
  let recovered = false;
  await page.route("**/api/v1/sessions/s1", (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    if (!recovered) return route.fulfill({ json: sessionBody() });
    const body = sessionBody();
    body.turns[0].answer = "Separate chaining.";
    body.turns.push({
      turn_index: 2,
      question_area: "Hashmaps",
      question: "What is a load factor?",
      answer: null,
      evaluation: null,
    });
    return route.fulfill({ json: body });
  });
  await page.route("**/api/v1/sessions/s1/turns", async (route) => {
    posts.push(route.request().postDataJSON().expected_turn_index);
    if (posts.length === 1) {
      return route.fulfill({
        status: 503,
        json: { detail: "turn_retryable", retry_after: 0 },
      });
    }
    await new Promise((resolve) => setTimeout(resolve, 400));
    recovered = true;
    return route.fulfill({
      json: {
        completed: false,
        evaluation: { coverage: "partial", strengths: [], gaps: [] },
        turn: {
          turn_index: 2,
          question_area: "Hashmaps",
          question: "What is a load factor?",
          answer: null,
          evaluation: null,
        },
      },
    });
  });
  await page.goto("/tracks/t1/interview/s1");
  const composer = page.getByTestId("answer-composer").locator("textarea");
  await composer.fill("Separate chaining.");
  await page.getByTestId("submit-answer").click();
  await expect(page.getByTestId("interview-evaluating")).toContainText(
    "Taking a moment…",
  );
  await expect(page.getByRole("button", { name: "Next question" })).toBeVisible();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText("What is a load factor?")).toBeVisible();
  expect(posts).toEqual([1, 1]);
});

test("answer text preserved after retry failure", async ({ page }) => {
  await mockShell(page);
  await page.route("**/api/v1/sessions/s1", (route) => {
    if (route.request().method() !== "GET") return route.fallback();
    return route.fulfill({ json: sessionBody() });
  });
  await page.route("**/api/v1/sessions/s1/turns", (route) =>
    route.fulfill({
      status: 503,
      json: { detail: "turn_retryable", retry_after: 0 },
    }),
  );
  await page.goto("/tracks/t1/interview/s1");
  const composer = page.getByTestId("answer-composer").locator("textarea");
  await composer.fill("Separate chaining.");
  await page.getByTestId("submit-answer").click();
  await expect(page.getByTestId("turn-retry")).toHaveText("Please try again");
  await expect(composer).toHaveValue("Separate chaining.");
});
