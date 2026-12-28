#!/usr/bin/env node
// Replay a plan against a browser game with Playwright and write a report.
//   npm i -D playwright && npx playwright install chromium
//   node playtest.mjs plans/first-delivery.json [--headed] [--out playtest-out]
// Exit 0 = every expect passed and no page errors; 1 = failures; 2 = bad plan or setup.
import fs from "node:fs";
import path from "node:path";
import { validate, expand, toPixels } from "./plan.mjs";

const args = process.argv.slice(2);
const planPath = args.find((a) => !a.startsWith("--"));
const outDir = args.includes("--out") ? args[args.indexOf("--out") + 1] : "playtest-out";
if (!planPath) { console.error("usage: node playtest.mjs plan.json [--headed] [--out dir]"); process.exit(2); }
const plan = JSON.parse(fs.readFileSync(planPath, "utf8"));
const errors = validate(plan);
if (errors.length) { console.log(JSON.stringify({ plan: planPath, errors, pass: false }, null, 1)); process.exit(2); }

let chromium;
try { ({ chromium } = await import("playwright")); }
catch { console.error("Playwright missing: npm i -D playwright && npx playwright install chromium"); process.exit(2); }

fs.mkdirSync(outDir, { recursive: true });
const report = { plan: planPath, url: plan.url, started: new Date().toISOString(), steps: [], expects: [], console: [], pageErrors: [], shots: [], frames: [] };
const browser = await chromium.launch({ headless: !args.includes("--headed") });
const [w, h] = plan.viewport ?? [1280, 720];
const context = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: !!plan.touch, isMobile: !!plan.touch, deviceScaleFactor: plan.touch ? 2 : 1 });
const page = await context.newPage();
page.on("console", (m) => { if (["error", "warning"].includes(m.type())) report.console.push({ type: m.type(), text: m.text().slice(0, 500) }); });
page.on("pageerror", (e) => report.pageErrors.push(String(e).slice(0, 500)));

const t0 = Date.now();
try {
  await page.goto(plan.url, { waitUntil: "load", timeout: 60000 });
  const canvas = page.locator(plan.canvas ?? "canvas").first();
  await canvas.waitFor({ timeout: 20000 });
  const box = async () => (await canvas.boundingBox()) ?? { x: 0, y: 0, width: w, height: h };
  await canvas.click({ position: { x: 5, y: 5 } }).catch(() => {}); // focus + unlock audio, like a first tap

  for (const s of expand(plan.steps)) {
    const at = Date.now() - t0;
    switch (s.op) {
      case "wait": await page.waitForTimeout(s.value ?? s.ms); break;
      case "waitFor": await page.waitForFunction(s.value, null, { timeout: s.timeoutMs ?? 10000 }); break;
      case "press":
        if (s.holdMs) { await page.keyboard.down(s.key); await page.waitForTimeout(s.holdMs); await page.keyboard.up(s.key); }
        else await page.keyboard.press(s.key);
        break;
      case "click": { const [x, y] = toPixels(s.value, await box()); await page.mouse.click(x, y); break; }
      case "tap": { const [x, y] = toPixels(s.value, await box()); await page.touchscreen.tap(x, y); break; }
      case "down": { const [x, y] = toPixels(s.at, await box()); await page.mouse.move(x, y); await page.mouse.down(); break; }
      case "move": { const [x, y] = toPixels(s.at, await box()); await page.mouse.move(x, y); await page.waitForTimeout(s.afterMs); break; }
      case "up": await page.mouse.up(); break;
      case "shot": { const f = path.join(outDir, `${s.value}.png`); await page.screenshot({ path: f }); report.shots.push(f); break; }
      case "expect": {
        let ok = false, value;
        try { value = await page.evaluate(s.value); ok = !!value; } catch (e) { value = String(e); }
        report.expects.push({ expr: s.value, label: s.label, ok, value: typeof value === "object" ? JSON.stringify(value) : value });
        if (!ok) await page.screenshot({ path: path.join(outDir, `fail-${report.expects.length}.png`) });
        break;
      }
      case "frames": {
        const times = await page.evaluate((ms) => new Promise((res) => {
          const out = []; let last = performance.now(); const end = last + ms;
          const f = (t) => { out.push(t - last); last = t; t < end ? requestAnimationFrame(f) : res(out); };
          requestAnimationFrame(f);
        }), s.value);
        report.frames.push(...times);
        break;
      }
    }
    report.steps.push({ at, op: s.op });
  }
} catch (e) {
  report.crash = String(e).slice(0, 800);
  await page.screenshot({ path: path.join(outDir, "crash.png") }).catch(() => {});
}
await browser.close();

const failed = report.expects.filter((x) => !x.ok);
report.pass = !report.crash && failed.length === 0 && report.pageErrors.length === 0;
report.seconds = Math.round((Date.now() - t0) / 100) / 10;
fs.writeFileSync(path.join(outDir, "report.json"), JSON.stringify(report, null, 1));
if (report.frames.length) fs.writeFileSync(path.join(outDir, "frames.json"), JSON.stringify(report.frames));
console.log(JSON.stringify({ pass: report.pass, expects: `${report.expects.length - failed.length}/${report.expects.length}`, failed,
  pageErrors: report.pageErrors, consoleErrors: report.console.filter((c) => c.type === "error").length, crash: report.crash, out: outDir }, null, 1));
process.exit(report.pass ? 0 : 1);
