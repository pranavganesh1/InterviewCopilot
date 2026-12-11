import { expect, test } from "@playwright/test";
import { classifyQuestion } from "../src/features/coding-workspace/questionKind";
import { formatCodeAnswer } from "../src/features/coding-workspace/templates";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

test.describe("question classification", () => {
  test("coding vs conceptual heuristics", () => {
    expect(
      classifyQuestion(
        "Arrays",
        "Write a function that returns two numbers that sum to target.",
      ),
    ).toBe("coding");
    expect(
      classifyQuestion("DSA", "Implement binary search on a sorted array."),
    ).toBe("coding");
    expect(
      classifyQuestion("Hashmaps", "Explain hash collisions."),
    ).toBe("text");
    expect(
      classifyQuestion(
        "Behavioral",
        "Tell me about a time you resolved a conflict on your team.",
      ),
    ).toBe("text");
    expect(
      classifyQuestion("System Design", "Describe CAP theorem trade-offs."),
    ).toBe("text");
  });

  test("formatCodeAnswer wraps language fence", () => {
    const out = formatCodeAnswer("python", "def solve():\n    return 1\n");
    expect(out).toContain("Language: Python");
    expect(out).toContain("```python");
    expect(out).toContain("def solve()");
  });
});

test.beforeEach(async ({ page }) => {
  await page.route("**/api/v1/auth/me", (route) =>
    route.fulfill({ json: USER }),
  );
});

test("coding question shows workspace; text question keeps textarea", async ({
  page,
}) => {
  const codingTurns = [
    {
      turn_index: 1,
      question_area: "Arrays",
      question:
        "Write a function that finds two numbers in an array that sum to a target.\nConstraints:\n- 2 <= n <= 10^4\nExample 1:\nInput: [2,7,11], 9\nOutput: [0,1]",
      answer: null as string | null,
      evaluation: null,
      assistance_level: 0,
    },
  ];

  await page.route("**/api/v1/sessions/code1", (route) =>
    route.fulfill({
      json: {
        session: {
          id: "code1",
          track_id: "t1",
          mode: "guided",
          status: "in_progress",
        },
        turns: codingTurns,
      },
    }),
  );

  await page.route("**/tracks/t1/interview/code1", async route => {
    const response = await route.fetch();
    await route.fulfill({
      response,
      headers: { ...response.headers(), "content-security-policy": "script-src 'self'; worker-src 'self' blob:" },
    });
  });

  await page.goto("/tracks/t1/interview/code1");
  const workspace = page.getByTestId("coding-workspace");
  await expect(workspace).toBeVisible();
  await expect(workspace.getByRole("button", { name: "Python" })).toBeVisible();
  await expect(workspace.getByRole("button", { name: "Java" })).toBeVisible();
  await expect(workspace.getByRole("button", { name: "C" })).toBeVisible();
  const runBtn = workspace.getByTestId("run-disabled");
  await expect(runBtn).toBeVisible();
  await expect(runBtn).toBeDisabled();
  await expect(workspace.getByRole("button", { name: "Submit Answer" })).toBeVisible();
  await expect(workspace.getByTestId("ai-reviewed-badge")).toHaveText(
    /AI-reviewed, not executed/i,
  );
  await expect(page.getByRole("heading", { name: "Need Help?" })).toBeVisible();

  const editor = workspace.locator(".monaco-editor");
  await expect(editor).toBeVisible({ timeout: 15_000 });
  await editor.locator(".view-line").first().click();
  await page.keyboard.press("ControlOrMeta+a");
  await page.keyboard.insertText("print(42)");
  const submitted = page.waitForRequest(req =>
    req.method() === "POST" && req.url().endsWith("/sessions/code1/turns"));
  await page.route("**/sessions/code1/turns", route => route.fulfill({ status: 503, json: { detail: "unavailable" } }));
  await workspace.getByRole("button", { name: "Submit Answer" }).click();
  expect((await submitted).postDataJSON().answer).toContain("print(42)");

  // Text / conceptual path still uses the classic answer box.
  await page.route("**/api/v1/sessions/text1", (route) =>
    route.fulfill({
      json: {
        session: {
          id: "text1",
          track_id: "t1",
          mode: "strict",
          status: "in_progress",
        },
        turns: [
          {
            turn_index: 1,
            question_area: "Behavioral",
            question: "Tell me about a time you led a difficult project.",
            answer: null,
            evaluation: null,
          },
        ],
      },
    }),
  );
  await page.goto("/tracks/t1/interview/text1");
  await expect(page.getByTestId("coding-workspace")).toHaveCount(0);
  // Text answers expose both an inline and sticky-dock Submit control; target
  // the dock test id used by the rest of the interview e2e suite.
  await expect(page.getByTestId("submit-answer")).toBeVisible();
  await expect(
    page.getByPlaceholder(/no hints in strict mode/i),
  ).toBeVisible();
});

test("language tabs switch without leaving workspace", async ({ page }) => {
  await page.route("**/api/v1/sessions/code2", (route) =>
    route.fulfill({
      json: {
        session: {
          id: "code2",
          track_id: "t1",
          mode: "strict",
          status: "in_progress",
        },
        turns: [
          {
            turn_index: 1,
            question_area: "Algorithms",
            question: "Implement merge sort and discuss its time complexity.",
            answer: null,
            evaluation: null,
            assistance_level: 0,
          },
        ],
      },
    }),
  );
  await page.goto("/tracks/t1/interview/code2");
  const workspace = page.getByTestId("coding-workspace");
  await workspace.getByRole("button", { name: "Java" }).click();
  await expect(workspace.getByRole("button", { name: "Java" })).toHaveClass(
    /bg-accent-soft/,
  );
  await workspace.getByRole("button", { name: "C" }).click();
  await expect(workspace.getByRole("button", { name: "C" })).toHaveClass(
    /bg-accent-soft/,
  );
  await expect(
    page.getByText(/Strict mode: no solutions before you submit/i),
  ).toBeVisible();
});
