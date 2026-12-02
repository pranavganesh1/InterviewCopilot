import { expect, test, type Page } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
  onboarding_completed: true,
};

function sessionRoute(page: Page, turns: Array<Record<string, unknown>>) {
  return page.route("**/api/v1/sessions/s1", (route) => {
    if (route.request().url().includes("/turns")) return route.fallback();
    return route.fulfill({
      json: {
        session: {
          id: "s1",
          track_id: "t1",
          mode: "strict",
          status: "in_progress",
          engine: "explorative",
        },
        turns,
      },
    });
  });
}

test("explorative interview accepts an answer and shows the next question", async ({ page }) => {
  const turns = [
    {
      turn_index: 1,
      question_area: "Arrays",
      question: "How does a hashmap place a key?",
      answer: null as string | null,
      evaluation: null as Record<string, unknown> | null,
    },
  ];
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/refresh", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/v1/config/public", (route) =>
    route.fulfill({ json: { streaming: false } }),
  );
  await sessionRoute(page, turns);
  await page.route("**/api/v1/sessions/s1/turns", (route) => {
    turns[0].answer = "The hash picks a bucket.";
    turns[0].evaluation = { coverage: "partial", strengths: ["Clear"], gaps: [] };
    turns.push({
      turn_index: 2,
      question_area: "Arrays",
      question: "What happens when two keys land in one bucket?",
      answer: null,
      evaluation: null,
    });
    return route.fulfill({
      json: {
        completed: false,
        evaluation: turns[0].evaluation,
        turn: turns[1],
      },
    });
  });

  await page.goto("/tracks/t1/interview/s1");
  await expect(page.getByText("How does a hashmap place a key?")).toBeVisible();
  await page.fill("textarea", "The hash picks a bucket and the key is stored there.");
  await page.getByTestId("submit-answer").click();
  await page.getByRole("button", { name: "Next question" }).click();
  await expect(page.getByText("What happens when two keys land in one bucket?")).toBeVisible();
});
