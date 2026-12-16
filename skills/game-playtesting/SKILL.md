---
name: game-playtesting
description: Have a coding agent play your game and report bugs, with screenshots. Use when asked to playtest, smoke-test or check a build of a web game (Playwright) or a Unity or other desktop game (DeskDive over MCP).
---

# Game playtesting with an agent

An agent can't judge game feel, but it can play a set path every build and catch what breaks: a button that does nothing, a stuck screen, a score that doesn't change, a console error. This skill is the loop for that.

## Pick the tool

| Game | Tool | Why |
|---|---|---|
| Web game (canvas, React Three Fiber, DOM) | **Playwright** | Steady, headless, reads console errors and game state directly. No screen takeover. |
| Unity or other desktop build | **DeskDive** (`lymvista/DeskDive`) over MCP | Sees the screen and drives the real mouse and keyboard, so it works where Playwright can't reach. |
| Game logic (rules, scoring, economy) | Unit tests (Vitest, Unity Test Framework play mode tests) | Faster and exact. Use the agent for what tests can't see. |

## 1. Write the playtest path first

Keep one file per path in the game repo, e.g. `docs/playtest/first-delivery.md`:

```md
# First delivery
Start: fresh save, ?debug&seed=1
1. Title screen shows. Press Start.          Expect: shift HUD visible, money 0
2. Accept the first order.                   Expect: route arrow on screen
3. Drive to the shop, pick up.               Expect: bag icon filled
4. Deliver.                                  Expect: money > 0, rating shown
Fail if: any step stuck > 10 s, console error, crash, text off screen
```

Make the game easy to test:
- A `?debug` flag (or Unity dev build define) that shows FPS, state name and seed.
- A fixed `seed` so runs repeat.
- A `?fast` / time-scale option so a 5 minute path runs in 1.
- A tiny state hook for web games: `window.__game = { state, money, scene }`, read by the test instead of guessing from pixels.

## 2. Run the loop

For every step: **look, act, look again, compare to Expect, log**. Never chain actions blind.

### Web game with Playwright

```ts
import { test, expect } from "@playwright/test";

test("first delivery", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", m => m.type() === "error" && errors.push(m.text()));
  page.on("pageerror", e => errors.push(String(e)));

  await page.goto("http://localhost:5173/?debug&seed=1&fast");
  await page.getByRole("button", { name: "Start" }).click();          // DOM UI
  await expect.poll(() => page.evaluate(() => (window as any).__game.scene)).toBe("shift");
  await page.screenshot({ path: "playtest/01-shift.png" });

  const canvas = page.locator("canvas");                                // in-canvas UI
  const box = (await canvas.boundingBox())!;
  await page.mouse.click(box.x + box.width * 0.5, box.y + box.height * 0.8);
  await page.keyboard.down("KeyW"); await page.waitForTimeout(1500); await page.keyboard.up("KeyW");
  await page.screenshot({ path: "playtest/02-driving.png" });

  expect(errors).toEqual([]);
});
```

Run `npx playwright test --headed` once to watch it, then headless in CI. Use `--project=webkit` too if the game targets iPhone.

### Unity or desktop build with DeskDive

Setup (once, on the **test machine**, see safety below):
1. Build from source and read it first: `cargo install --locked --git https://github.com/lymvista/DeskDive` (Rust 1.89+). Avoid the `curl | sh` installer on a machine you care about.
2. `deskdive doctor` must show capture and input injection ok. Linux X11 is the best tested; macOS and Windows are supported but less tested.
3. Add it to Claude Code: `claude mcp add deskdive -- "$(which deskdive)" mcp` (or `deskdive mcp --print-config` for other hosts). No AI model key is needed in this mode: Claude Code is the brain, DeskDive is the hands.

Tools you get:
- `desktop_observe`: screenshot (PNG) plus screen size, pointer and active window. Pass the returned `envelope` to the next act so stale actions are rejected.
- `desktop_act`: one action at a time, e.g. `{"click":{"target":{"point":{"x":0.18,"y":0.36}},"button":"left","count":1}}`, `{"text":"hello"}`, `{"key":{"chord":["Return"]}}`, `{"scroll":...}`, `{"wait":{"secs":1,"nanos":0}}`. Points are 0 to 1 of the screen, not pixels.
- `session_status`, `session_stop`, `session_resume`, `overlay_annotate`.

Loop per step: `desktop_observe`, find the target in the screenshot, convert pixels to 0 to 1 (`x / width`, `y / height`), `desktop_act`, `desktop_observe` again, check the Expect line, save the screenshot with the step number.

Tips:
- Run the game windowed at a fixed size (e.g. 1280x720) so coordinates repeat between runs.
- Hold a key with a `key` chord plus a `wait`; for driving games prefer a debug "autopilot" or teleport flag over long key holds.
- A Linux build of a Unity game can run on a virtual screen (`Xvfb :99 -screen 0 1280x800x24`, `DISPLAY=:99`), so a cloud box can playtest without a monitor.

### DeskDive safety (tested 2026-12-16, v0.1.1)

- Clicks on a target **named** "Delete", "Buy", "Send" and the like, and typed shell delete commands (`rm -rf`), are held until a person presses Confirm on the screen. A remote confirm is refused.
- **Gap:** a click by **screen position** on the same Delete button went straight through. The check reads names, not what is under the pointer.
- So: only run it on a test machine, VM or virtual screen with a throwaway save and no personal files open. Never point it at a real store, wallet or account. Moving your own mouse or pressing Escape twice stops it.
- It sends screenshots only to the AI service you configure; in MCP mode that is your coding agent.

Measured on a cloud box (virtual screen): capture about 4 ms, click or type about 3 to 10 ms per action, 232 of its own tests passed. The author's faster numbers are from their own machine.

## 3. Report

Write `playtest/REPORT.md` and keep the screenshots beside it:

```md
# Playtest: first delivery, build 0.3.2, 2026-12-16
Result: FAIL at step 3
| Step | Result | Screenshot | Note |
|---|---|---|---|
| 1 Start | pass | 01-shift.png | |
| 2 Accept order | pass | 02-order.png | |
| 3 Pick up | FAIL | 03-shop.png | bag icon stays empty after 10 s |
Console errors: none
Bugs:
1. Pick-up trigger misses when arriving from the north side (repeat: seed=1, step 3).
```

One bug per line, with how to repeat it. Say what the agent could not judge (feel, difficulty, fun) so a person plays that part.

## Checklist

- [ ] Playtest path written with an Expect per step
- [ ] Debug flag, fixed seed and fast mode in the build
- [ ] Right tool: Playwright for web, DeskDive for desktop builds
- [ ] DeskDive only on a test machine or virtual screen
- [ ] Report with pass/fail per step, screenshots and repeat steps
