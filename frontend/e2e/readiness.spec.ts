import { expect, test } from "@playwright/test";

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

const READY = {
  disclaimer:
    "Based only on what your resume says. We cannot verify claims. This helps you prepare.",
  empty: false,
  summary: { clear: 1, add_detail: 1, be_ready: 1 },
  items: [
    {
      vault_item_id: "v1",
      category: "project",
      title: "Campus nav",
      claims: [
        {
          claim: "cut average route time by 18% using A/B tests",
          excerpt: "cut average route time by 18% using A/B tests",
          category: "metric",
          status: "be_ready",
          status_reason: "Interviewers often ask about this.",
          questions: ["How did you measure the 18% improvement?"],
          tips: ["Prepare the measurement window and method."],
          stronger_phrasing:
            "cut average route time by 18% measured by [your metric], if accurate.",
        },
        {
          claim: "Used FastAPI and Postgres",
          excerpt: "stack: FastAPI + Postgres",
          category: "technology",
          status: "clear",
          questions: [],
          tips: [],
          stronger_phrasing: "",
        },
        {
          claim: "Led the backend rewrite",
          excerpt: "Led the backend rewrite",
          category: "ownership",
          status: "add_detail",
          questions: ["What did you personally own on the rewrite?"],
          tips: ["Clarify team size and your decisions."],
          stronger_phrasing: "As [your role] on a [team size] effort, Led the backend rewrite, if accurate.",
        },
      ],
    },
  ],
  consistency_hints: [
    { message: "You may be asked how Kubernetes connects to your projects.", related_item_ids: ["s1"] },
  ],
  claim_seeds: [
    {
      vault_item_id: "v1",
      claim: "cut average route time by 18% using A/B tests",
      title: "Campus nav",
    },
  ],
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
  await page.route("**/api/v1/me/career-intelligence", (route) =>
    route.fulfill({
      json: {
        disclaimer: "Based on interview evidence — not a hiring prediction.",
        career_readiness: {
          level: "developing",
          summary: "Building evidence across completed interviews.",
          target_role: "Backend Intern",
          evidence_index: 42,
          evidence_method: "demonstrated concept coverage",
        },
        strengths: [{ concept: "SQL joins", last_coverage: "good", times_asked: 2 }],
        improvement_areas: [
          { concept: "Indexing", last_coverage: "none", times_asked: 1 },
        ],
        developing: [{ concept: "Transactions", last_coverage: "partial", times_asked: 1 }],
        not_yet_assessed: ["Caching"],
        progress: {
          available: false,
          reason: "Need at least two completed interviews for comparison.",
        },
        recommendations: [
          {
            topic: "Indexing",
            why: "Weak coverage in the last interview.",
            evidence: "last_coverage=none",
            evidence_basis: {
              kind: "demonstrated_weakness",
              source: "interview_turns",
            },
            practice: "Explain B-tree indexes with an example.",
            track_subject: "Systems",
          },
        ],
        roadmap: [
          {
            order: 1,
            topic: "Indexing",
            reason: "Demonstrated gap",
            activity: "Practice index selection",
            priority: "high",
          },
        ],
        next_actions: [
          {
            kind: "practice_weak",
            title: "Practice indexing",
            reason: "Recent weak coverage",
            action_label: "Practice weak areas",
            href: "/",
          },
        ],
        knowledge_gaps: {
          demonstrated_weaknesses: [
            { concept: "Indexing", status: "demonstrated_weakness" },
          ],
          needs_improvement: [
            { concept: "Transactions", status: "needs_improvement" },
          ],
          not_assessed: ["Caching"],
          claimed_skills_without_interview: ["Kubernetes"],
          unverified_claims: ["Kubernetes"],
          policy: {
            unknown_is_not_weak: true,
            claims_are_not_proof: true,
            note: "Not-assessed and unverified claims are not weaknesses.",
          },
        },
        project_intelligence: {
          projects: [
            {
              name: "Campus nav",
              technologies: ["FastAPI", "Postgres"],
              contribution: "Backend routing",
              needs_clarification: ["Clarify ownership of the A/B tests"],
              discussion_ready: false,
              evidence_kind: "claim",
            },
          ],
          internships: [],
          note: "Project details are candidate claims until defended in an interview.",
        },
        project_defense: null,
      },
    }),
  );
  await page.route("**/api/v1/tracks", (route) =>
    route.fulfill({
      json: [
        {
          id: "t1",
          track_type: "topic",
          subject: "Systems",
          company: null,
          status: "active",
          created_at: "2026-11-01T00:00:00Z",
        },
      ],
    }),
  );
  await page.route("**/api/v1/vault/items", (route) =>
    route.fulfill({
      json: [
        {
          id: "v1",
          category: "project",
          title: "Campus nav",
          details: { note: "cut average route time by 18%" },
        },
      ],
    }),
  );
  await page.route("**/api/v1/tracks/*/progression", (route) =>
    route.fulfill({
      json: { track_id: "t1", strict_completed: 0, guided_state: "LOCKED" },
    }),
  );
  await page.route("**/api/v1/tracks/*/open-session", (route) =>
    route.fulfill({ json: { session: null } }),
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
});

test("page renders summary, badges, expandable questions, and copy", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.route("**/api/v1/vault/readiness", (route) =>
    route.fulfill({ json: READY }),
  );
  await page.goto("/readiness");
  await expect(page.getByTestId("readiness-disclaimer")).toContainText(
    "We cannot verify claims",
  );
  await expect(page.getByTestId("readiness-summary")).toBeVisible();
  await expect(page.getByText("Be ready to explain")).toBeVisible();
  await expect(
    page.getByTestId("readiness-summary").getByText("Add detail"),
  ).toBeVisible();
  await expect(page.locator("span").filter({ hasText: "Add detail" })).toBeVisible();
  await expect(page.getByText("Clear").first()).toBeVisible();
  const expand = page.getByRole("button", { name: "Questions you may face" }).first();
  await expand.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByText("How did you measure the 18% improvement?")).toBeVisible();
  const copyBtn = page.getByRole("button", { name: "Copy" }).first();
  await expect(copyBtn).toBeVisible();
  await copyBtn.click();
  await expect(page.getByRole("button", { name: /Copied|Copy/ }).first()).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(overflow).toBeLessThanOrEqual(376);
});

test("Refresh and error Retry", async ({ page }) => {
  let calls = 0;
  await page.route("**/api/v1/vault/readiness", (route) => {
    calls += 1;
    if (calls === 1) {
      return route.fulfill({ status: 503, json: { detail: "busy" } });
    }
    return route.fulfill({ json: READY });
  });
  await page.goto("/readiness");
  await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByTestId("readiness-summary")).toBeVisible();
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect.poll(() => calls).toBeGreaterThanOrEqual(3);
});

test("Practice these claims opens start popup with resume on", async ({ page }) => {
  let posted: Record<string, unknown> | null = null;
  await page.route("**/api/v1/vault/readiness", (route) =>
    route.fulfill({ json: READY }),
  );
  await page.route("**/api/v1/tracks/t1/sessions", async (route) => {
    posted = route.request().postDataJSON() as Record<string, unknown>;
    await route.fulfill({
      json: {
        session: { id: "s1", track_id: "t1", mode: "strict", status: "in_progress" },
        turn: { question: "About your latency claim?" },
      },
    });
  });
  await page.route("**/api/v1/sessions/s1", (route) =>
    route.fulfill({
      json: {
        session: {
          id: "s1",
          track_id: "t1",
          mode: "strict",
          status: "in_progress",
          duration_minutes: 60,
          created_at: "2026-11-10T00:00:00Z",
          max_turns: 15,
        },
        turns: [
          {
            turn_index: 1,
            question_area: "Projects",
            question: "About your latency claim?",
            answer: null,
          },
        ],
      },
    }),
  );

  await page.goto("/readiness");
  await page.getByRole("button", { name: "Practice these claims" }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog).toBeVisible();
  await expect(dialog.getByLabel("Use my resume and projects")).toBeChecked();
  await dialog.getByRole("button", { name: "Start interview", exact: true }).click();
  await expect(page).toHaveURL(/\/tracks\/t1\/interview\/s1/);
  expect(posted && posted.use_resume).toBe(true);
  const seeds = posted && posted.claim_seeds;
  expect(Array.isArray(seeds)).toBe(true);
  expect((seeds as unknown[]).length).toBeGreaterThan(0);
});

test("career intelligence shows distinct competency categories", async ({ page }) => {
  await page.route("**/api/v1/vault/readiness", (route) =>
    route.fulfill({ json: READY }),
  );
  await page.goto("/readiness");
  await expect(page.getByTestId("career-intelligence")).toBeVisible();
  await expect(page.getByTestId("competency-overview")).toBeVisible();
  await expect(page.getByTestId("competency-strengths")).toContainText("SQL joins");
  await expect(page.getByTestId("competency-improve")).toContainText("Indexing");
  await expect(page.getByTestId("competency-partial")).toContainText("Transactions");
  await expect(page.getByTestId("competency-not-assessed")).toContainText("Caching");
  await expect(page.getByTestId("competency-claims")).toContainText("Kubernetes");
  await expect(page.getByTestId("competency-policy")).toContainText(
    "not weaknesses",
  );
  await expect(page.getByTestId("project-prep-panel")).toContainText("Campus nav");
  await expect(page.getByTestId("career-preparation-loop")).toBeVisible();
  await expect(page.getByTestId("career-recommendations")).toContainText(
    "Evidence basis: demonstrated weakness · interview turns",
  );
});

test("empty state", async ({ page }) => {
  await page.route("**/api/v1/vault/readiness", (route) =>
    route.fulfill({
      json: {
        disclaimer: READY.disclaimer,
        empty: true,
        empty_hint: "Add a project or internship in onboarding or your vault to run a readiness check.",
        summary: { clear: 0, add_detail: 0, be_ready: 0 },
        items: [],
        consistency_hints: [],
        claim_seeds: [],
      },
    }),
  );
  await page.goto("/readiness");
  await expect(page.getByTestId("readiness-empty")).toBeVisible();
  await expect(page.getByRole("link", { name: /Add projects/i })).toBeVisible();
});

test("automatic readiness check runs once", async ({ page }) => {
  let calls = 0;
  await page.route("**/api/v1/vault/readiness", (route) => {
    calls += 1;
    return route.fulfill({ json: READY });
  });
  await page.goto("/readiness");
  await expect(page.getByTestId("readiness-summary")).toBeVisible();
  await expect.poll(() => calls).toBe(1);
});

test("readiness rate limit stays in the page error state", async ({ page }) => {
  await page.route("**/api/v1/vault/readiness", (route) =>
    route.fulfill({
      status: 429,
      json: { detail: "Please wait a moment before running another readiness check." },
    }),
  );
  await page.goto("/readiness");
  await expect(page.getByTestId("route-error-boundary")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  await expect(page.getByText("Please wait a moment before running another readiness check.")).toBeVisible();
});

test("review requirements, inspect evidence and start a focused strict session", async ({ page }) => {
  await page.route("**/api/v1/tracks/*/progression", route =>
    route.fulfill({json:{guided_available:true, strict_completed:4}}),
  );
  const assessment = {
    role: "Backend Engineer", requirements: ["SQL", "Teamwork"], coverage: 0, covered: 0,
    alignment: {demonstrated: [], developing: [], gaps: [], unassessed: ["Teamwork"], insufficient: ["SQL"]},
    counts: {"Demonstrated strength":0, Developing:0, "Needs improvement":0, "Insufficient evidence":1, "Not assessed":1},
    competencies: [
      {domain:"technical", name:"SQL", state:"Insufficient evidence", required:true,
        strength:75, confidence:"Low", reason:"One independent answer.", next:"Try a new SQL question.",
        evidence:[{turn_id:"q1", session_id:"s1", result:"good", question:"How does a left join handle unmatched rows?",
          source:"conceptual", assisted:false, difficulty:"intermediate", date:"2026-12-21", strengths:[], gaps:[]}]},
      {domain:"professional", name:"Teamwork",state:"Not assessed", required:true,
        strength:null, confidence:null, reason:"No scored answers.",next:"Answer independently.", evidence:[]},
    ],
    actions:[{domain:"technical",name:"SQL", reason:"Insufficient evidence", step:"Try a different query."}],
    history:[],
  };
  await page.route("**/api/v1/me/career-intelligence", route => route.fulfill({json:{
    assessment, project_intelligence: {projects: [{name:"Campus nav",documentation_gaps:["scope"]}]},
  }}));
  await page.route("**/api/v1/tracks", route => route.fulfill({json:[
    {id:"t1",subject:"Systems"}, {id:"t2",subject:"Data engineering"},
  ]}));
  await page.route("**/api/v1/vault/readiness", route => route.fulfill({json:READY}));
  await page.route("**/api/v1/me/career-intelligence/suggest", route=>route.fulfill({json:{requirements:["Python"],preferred:["Docker"]}}));
  await page.route("**/api/v1/me/career-intelligence/target", route=>{
    expect(route.request().postDataJSON()).toEqual({role:"Data analyst",requirements:["Python","SQL"],preferred:["Docker"]});
    assessment.role="Data analyst";
    assessment.requirements=["Python","SQL"];
    return route.fulfill({json:{}});
  });
  await page.goto("/readiness");
  await expect(page.getByText("Insufficient evidence", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Gaps with evidence")).toBeVisible();
  const editor = page.locator("summary").filter({hasText:"Edit requirements"});
  await editor.focus();
  await page.keyboard.press("Enter");
  await page.getByLabel("Role",{exact:true}).fill("Data analyst");
  await page.getByLabel("Job description (optional)").fill("Python");
  await page.getByRole("button",{name:"Suggest requirements"}).click();
  const draft = page.getByRole("textbox",{name:"Requirements, one per line",exact:true});
  await expect(draft).toHaveValue("Python");
  await draft.fill("Python\nSQL");
  await page.getByRole("button",{name:"Save role and requirements"}).click();
  await expect(editor).toContainText("Data analyst");
  await page.locator("#assess summary").filter({hasText:"SQL"}).click();
  await expect(page.getByText(/How does a left join/)).toBeVisible();
  await page.getByRole("button",{name:"Reassess SQL"}).click();
  const start = page.getByRole("button",{name:"Start strict interview"});
  await expect(start).toBeVisible();
  await page.route("**/api/v1/tracks/t1/sessions",route=>{
    expect(route.request().postDataJSON()).toMatchObject({assessment:{name:"SQL",domain:"technical"},mode:"strict"});
    return route.fulfill({status:409,json:{detail:"Track busy"}});
  });
  await start.click();
  await expect(page.getByTestId("start-error")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button",{name:"Professional",exact:true}).click();
  await expect(page.locator("#assess")).toContainText("Teamwork");
  await page.getByLabel("Interview track for assessments").selectOption("t2");
  await page.getByRole("button",{name:"Start Project Defence"}).click();
  await expect(page.getByRole("dialog")).toHaveAccessibleName("Data engineering");
  await page.keyboard.press("Escape");
  for(const width of [1920,1440,1280,1024,768,430,390,360]){
    await page.setViewportSize({width,height:900});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    await page.screenshot({ path: `test-results/readiness-${width}.png`, fullPage: true });
  }
});
