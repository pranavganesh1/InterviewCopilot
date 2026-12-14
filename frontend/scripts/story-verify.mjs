import { chromium } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";

const out = path.join(process.env.TEMP || "/tmp", "ic-story-engine");
fs.mkdirSync(out, { recursive: true });

const USER = {
  id: "u1",
  email: "student@example.com",
  name: "Student",
  picture_url: null,
};

const lessons = [
  ["packet", "net-packet"],
  ["paging", "os-paging"],
  ["dns", "net-dns"],
  ["cloud", "cloud-balance"],
  ["dsa", "dsa-bst"],
  ["db", "db-btree"],
  ["ml", "ml-forward"],
  ["cicd", "se-ci"],
  ["sd", "sd-chat"],
  ["os", "os-mutex"],
  ["arch", "arch-pipeline"],
  ["sec", "sec-firewall"],
];

const base = "http://127.0.0.1:5173";

async function prepare(page) {
  await page.route("**/api/v1/auth/me", (route) => route.fulfill({ json: USER }));
  await page.route("**/api/v1/auth/logout", (route) => route.fulfill({ json: { status: "ok" } }));
  await page.route("**/api/v1/auth/csrf", (route) =>
    route.fulfill({ json: { csrf_token: "test" }, headers: { "Set-Cookie": "ic_csrf=test; Path=/" } }),
  );
}

const browser = await chromium.launch({ channel: "chrome", headless: true });
const results = [];

for (const [name, id] of lessons) {
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  try {
    await prepare(page);
    await page.goto(`${base}/concept-studio/lessons/${id}`, { waitUntil: "networkidle", timeout: 60000 });
    await page.waitForTimeout(1500);
    const stage = page.getByTestId(/-stage$/).first();
    const workspace = page.getByTestId(/-workspace$/).first();
    const okStage = (await stage.count()) > 0 && (await stage.isVisible());
    const okWs = (await workspace.count()) > 0;
    const svg = page.locator("svg.stage-svg");
    const okSvg = (await svg.count()) > 0;
    const next = page.getByTestId(/-next$/).first();
    if (await next.count()) {
      await next.click({ force: true }).catch(() => {});
      await page.waitForTimeout(700);
    }
    const play = page.getByTestId(/-pause$/).first();
    if (await play.count()) {
      await play.click({ force: true }).catch(() => {});
      await page.waitForTimeout(400);
    }
    const file = path.join(out, `${name}.png`);
    await page.screenshot({ path: file, fullPage: false });
    results.push({ name, id, okStage, okWs, okSvg, file, url: page.url() });
  } catch (err) {
    results.push({ name, id, error: String(err) });
  }
  await page.close();
}

const page = await browser.newPage();
await prepare(page);
for (const [label, viewport] of [
  ["1920", { width: 1920, height: 1080 }],
  ["1440", { width: 1440, height: 900 }],
  ["1280", { width: 1280, height: 800 }],
  ["tablet", { width: 834, height: 1112 }],
  ["mobile", { width: 390, height: 844 }],
]) {
  await page.setViewportSize(viewport);
  await page.goto(`${base}/concept-studio/lessons/net-dns`, { waitUntil: "domcontentloaded", timeout: 60000 });
  await page.waitForTimeout(900);
  await page.screenshot({ path: path.join(out, `responsive-${label}.png`), fullPage: false });
}
await page.close();
await browser.close();

const summary = {
  out,
  playableExpected: 100,
  migrated: 100,
  sampledBrowser: results.length,
  okSvg: results.filter((r) => r.okSvg && !r.error).length,
  okWorkspace: results.filter((r) => r.okWs && !r.error).length,
  results,
};
fs.writeFileSync(path.join(out, "summary.json"), JSON.stringify(summary, null, 2));
console.log(JSON.stringify(summary, null, 2));
