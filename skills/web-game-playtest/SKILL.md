---
name: web-game-playtest
description: Repeatable automated playtests for browser games - a JSON replay plan (keys, holds, clicks and taps at canvas fractions, drags, waits on game state, expectations, screenshots, frame timing) run by a Playwright script that reports failures, page errors and console errors, plus how to expose a small test hook from the game. Use to smoke-test every build of a web game, catch regressions in input or flow, or collect frame times on a fixed path.
---

# Browser game playtest runner

`game-playtesting` covers the agent playtest loop and the bug report. This skill is the runner: the same path, every build, with pass/fail.

## 1. Give the game a test hook

Canvas games have no DOM to inspect, so expose a tiny read-only view of state in test builds:
```ts
// only with ?test=1 (or import.meta.env.DEV)
if (new URLSearchParams(location.search).has("test")) {
  (window as any).game = {
    get state() { return store.getState().screen; },              // "title" | "playing" | "results"
    get time() { return store.getState().elapsed; },
    get coins() { return store.getState().coins; },
    get player() { const p = store.getState().player; return { x: p.x, y: p.y, speed: p.speed }; },
  };
}
```
Also accept `?seed=` so a run uses a fixed random seed (`procedural-gen`), and consider `?speed=4` to run game time faster in tests.

## 2. Write a plan

```json
{
  "url": "http://localhost:5173/?seed=42&test=1",
  "viewport": [1280, 720],
  "steps": [
    { "waitFor": "window.game?.state === 'title'", "timeoutMs": 15000 },
    { "shot": "01-title" },
    { "press": "Enter" },
    { "waitFor": "window.game.state === 'playing'" },
    { "repeat": 3, "steps": [ { "press": "ArrowUp", "holdMs": 600 }, { "press": "ArrowLeft", "holdMs": 150 } ] },
    { "drag": [[0.2, 0.75], [0.5, 0.7], [0.8, 0.75]], "ms": 400 },
    { "frames": 3000 },
    { "expect": "window.game.player.speed > 0", "label": "rider moves" },
    { "shot": "02-playing" }
  ]
}
```
Steps: `wait` (ms), `waitFor` (a JS expression, with `timeoutMs`), `press` (a key, optional `holdMs`), `keys` (a list, with `gapMs`), `click` / `tap` (`[x, y]` as fractions of the canvas, so plans survive resolution changes; `tap` needs `"touch": true`), `drag` (2+ points, `ms`), `shot` (screenshot name), `expect` (expression that must be truthy, with a `label`), `repeat` (`times` + `steps`), `frames` (record frame times for N ms). Put plans in `tests/plans/` and keep them short: one per flow (first delivery, pause and resume, results screen, settings).

Prefer `waitFor` on game state over fixed `wait`s: fixed waits are either slow or flaky.

## 3. Run it

```bash
npm i -D playwright && npx playwright install chromium     # once
npm run dev &                                              # or serve the production build
node playtest.mjs tests/plans/first-delivery.json --out playtest-out
```
Writes `playtest-out/report.json` (every step with its time, expectations, console warnings and errors, page errors), screenshots, `fail-N.png` for each failed expectation, `crash.png` if a step threw, and `frames.json` for `performance-optimization`'s `frame_stats.py`. Exit 0 only when every expectation passed and the page threw no errors; 1 on failures; 2 for a bad plan or missing Playwright. `--headed` shows the browser.

For phones, set `"touch": true` and a phone viewport (`[390, 844]`); it emulates touch and a high-DPI screen. Real devices still need a manual check for performance and audio.

## Files here

- `plan.mjs`: `validate(plan)` (clear errors for bad steps), `expand(steps)` (repeats flattened, drags turned into smooth pointer moves about every 16 ms), `toPixels`.
- `playtest.mjs`: the Playwright runner.
- `example-plan.json`, `plan.test.mjs` (`node plan.test.mjs`).

Tested 28 Dec 2026: the example plan validated and expanded to 42 low-level steps (the 400 ms drag became 25 moves ending exactly on its last point); a deliberately bad plan produced 7 specific errors (bad URL, click outside the canvas, tap without touch, unsafe screenshot name, empty repeat, unknown step). The runner itself was syntax-checked but **not run against a browser**: browser downloads are blocked in the environment where it was written. Run it once on your machine against a dev build before relying on it in CI.

## In CI

```yaml
- run: npm ci && npx playwright install --with-deps chromium
- run: npm run build && (npx vite preview --port 5173 &) && npx wait-on http://localhost:5173
- run: for p in tests/plans/*.json; do node playtest.mjs "$p" --out "out/$(basename $p .json)" || exit 1; done
- uses: actions/upload-artifact@v4
  if: always()
  with: { name: playtest, path: out }
```
Headless Chromium in CI has no GPU: WebGL falls back to software rendering, so it's fine for flow tests and too slow for frame-time numbers. Measure performance on real hardware.

## Gotchas

- Audio and fullscreen need a user gesture; the runner clicks the canvas corner first.
- Key names follow Playwright (`ArrowLeft`, `Space`, `Enter`, `KeyW`); games reading `event.code` vs `event.key` may need different names.
- Expectations run in the page: keep them to reading state, never changing it.
- Pointer lock (mouse-look games) doesn't work headless; add a test-mode input path.

Related: `game-playtesting`, `game-verification-harness`, `performance-optimization`, `prototype-fast`.
