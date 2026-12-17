import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire("C:\\Users\\ahmad\\CODES\\ROW_MOTION_STUDIO\\Studio\\package.json");
const { chromium } = require("playwright");

const BASE_URL = process.env.ROW_UI_URL || "http://127.0.0.1:8820";
const OUT_DIR = process.env.ROW_UI_OUT || path.resolve("ai-production-team/runtime/ui-e2e");
fs.mkdirSync(OUT_DIR, { recursive: true });

const ALL_22_PAGES = [
  "executive", "ai-team", "director", "projects", "storyboard", "scene-manager",
  "character-studio", "animation-studio", "environment-studio", "cinematography",
  "vfx-studio", "render-farm", "video-editor", "quality-control",
  "asset-library", "model-manager", "skills-library", "engine-integrations",
  "evolution-center", "system-health", "logs", "settings",
];

async function launchBrowser() {
  for (const opts of [{ headless: true, channel: "chrome" }, { headless: true, channel: "msedge" }, { headless: true }]) {
    try { return await chromium.launch(opts); } catch (_) {}
  }
  throw new Error("No Chromium/Chrome/Edge browser executable available");
}

async function main() {
  const browser = await launchBrowser();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const pageErrors = [];
  const consoleErrors = [];
  page.on("pageerror", (e) => pageErrors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });

  await page.goto(BASE_URL, { waitUntil: "domcontentloaded", timeout: 25000 });
  await page.waitForSelector(".kpi-val", { timeout: 15000 });

  // 1. Verify Arabic RTL default & English LTR toggle
  const dirAr = await page.evaluate(() => document.documentElement.dir);
  await page.click("#lang-toggle");
  const dirEn = await page.evaluate(() => document.documentElement.dir);
  await page.click("#lang-toggle");
  const dirBackAr = await page.evaluate(() => document.documentElement.dir);

  // 2. Visit all 22 pages and verify each renders real content without errors
  const visitedPages = [];
  for (const pg of ALL_22_PAGES) {
    await page.click(`.nav-item[data-page="${pg}"]`);
    await page.waitForTimeout(120);
    const len = await page.evaluate(() => document.getElementById("page-content").innerText.trim().length);
    visitedPages.push({ page: pg, textLen: len });
    if (pg === "executive") {
      await page.screenshot({ path: path.join(OUT_DIR, "control_room_executive_ar.png"), fullPage: false });
    } else if (pg === "ai-team") {
      await page.screenshot({ path: path.join(OUT_DIR, "control_room_ai_team.png"), fullPage: false });
    }
  }

  // 3. Test Create Production + Pause + Stop + Persistence across reload
  await page.click('.nav-item[data-page="executive"]');
  await page.click("#btn-open-create");
  const testTitle = `UI_E2E_${Date.now()}`;
  await page.fill("#inp-title", testTitle);
  await page.fill("#inp-brief", "Browser E2E persistence verification");
  await page.selectOption("#inp-stage-mode", "preview");
  await page.click('button[type="submit"]');
  await page.waitForTimeout(700);

  await page.click('button[data-ctl="pause"]');
  await page.waitForTimeout(500);
  await page.click('button[data-ctl="stop"]');
  await page.waitForTimeout(500);

  // Reload and verify state persisted from SQLite backend
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForSelector(".kpi-val", { timeout: 15000 });
  await page.waitForTimeout(500);
  const bodyAfterReload = await page.evaluate(() => document.getElementById("page-content").innerText);
  const persistedOk = bodyAfterReload.includes(testTitle) && bodyAfterReload.toLowerCase().includes("stopped");

  await browser.close();

  const result = {
    base_url: BASE_URL,
    rtl_default_ar: dirAr === "rtl",
    ltr_toggle_en: dirEn === "ltr",
    rtl_restore_ar: dirBackAr === "rtl",
    pages_verified: visitedPages.length,
    all_22_non_empty: visitedPages.every((p) => p.textLen > 20),
    created_and_persisted_across_reload: persistedOk,
    test_title: testTitle,
    page_errors: pageErrors,
    console_errors: consoleErrors,
    screenshots: [
      path.join(OUT_DIR, "control_room_executive_ar.png"),
      path.join(OUT_DIR, "control_room_ai_team.png"),
    ],
    passed:
      dirAr === "rtl" &&
      dirEn === "ltr" &&
      dirBackAr === "rtl" &&
      visitedPages.length === 22 &&
      visitedPages.every((p) => p.textLen > 20) &&
      persistedOk &&
      pageErrors.length === 0,
  };

  const outJson = path.join(OUT_DIR, "ui_e2e_result.json");
  fs.writeFileSync(outJson, JSON.stringify(result, null, 2), "utf-8");
  console.log("UI_E2E_RESULT:" + JSON.stringify(result));
  if (!result.passed) process.exit(1);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
