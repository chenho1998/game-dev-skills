// Replay plans for browser games: validation and expansion into low-level steps. No browser needed here.
// A plan is JSON: { "url": "...", "viewport": [w, h], "touch": false, "steps": [ ... ] }
// Positions are fractions of the canvas (0..1), so plans survive resolution changes.

export const STEP_KINDS = {
  wait: ["ms"],                       // { "wait": 500 }
  waitFor: ["expr", "timeoutMs?"],    // { "waitFor": "window.game?.state === 'playing'" }
  press: ["key", "holdMs?"],          // { "press": "Space" } or { "press": "ArrowLeft", "holdMs": 400 }
  keys: ["sequence"],                 // { "keys": ["ArrowUp", "ArrowUp", "Space"] } with "gapMs"
  click: ["at"],                      // { "click": [0.5, 0.8] }
  tap: ["at"],                        // touch tap (needs "touch": true)
  drag: ["path", "ms?"],              // { "drag": [[0.2,0.8],[0.8,0.8]], "ms": 300 }
  shot: ["name"],                     // screenshot to out/<name>.png
  expect: ["expr", "label?"],         // { "expect": "window.game.coins > 0", "label": "got a coin" }
  repeat: ["times", "steps"],         // { "repeat": 3, "steps": [ ... ] }
  frames: ["ms"],                     // measure frame times for ms (requestAnimationFrame)
};

const kindOf = (s) => Object.keys(STEP_KINDS).find((k) => k in s);
const isPoint = (p) => Array.isArray(p) && p.length === 2 && p.every((v) => typeof v === "number" && v >= 0 && v <= 1);

export function validate(plan) {
  const errors = [];
  if (typeof plan?.url !== "string" || !/^https?:\/\//.test(plan.url) && !plan.url.startsWith("file:")) errors.push("url must be http(s) or file:");
  if (plan.viewport && !(Array.isArray(plan.viewport) && plan.viewport.length === 2)) errors.push("viewport must be [width, height]");
  const walk = (steps, path) => {
    if (!Array.isArray(steps) || steps.length === 0) { errors.push(`${path}: steps must be a non-empty list`); return; }
    steps.forEach((s, i) => {
      const where = `${path}[${i}]`, k = kindOf(s);
      if (!k) return errors.push(`${where}: unknown step ${JSON.stringify(s)}`);
      const v = s[k];
      if ((k === "click" || k === "tap") && !isPoint(v)) errors.push(`${where}: ${k} needs [x, y] between 0 and 1`);
      if (k === "tap" && !plan.touch) errors.push(`${where}: tap needs "touch": true in the plan`);
      if (k === "drag" && !(Array.isArray(v) && v.length >= 2 && v.every(isPoint))) errors.push(`${where}: drag needs 2+ points`);
      if ((k === "wait" || k === "frames") && !(typeof v === "number" && v >= 0 && v <= 120000)) errors.push(`${where}: ${k} needs ms 0..120000`);
      if ((k === "expect" || k === "waitFor") && typeof v !== "string") errors.push(`${where}: ${k} needs a JS expression string`);
      if (k === "shot" && !/^[\w.-]+$/.test(String(v))) errors.push(`${where}: shot name must be a plain file name`);
      if (k === "repeat") { if (!(Number.isInteger(v) && v > 0 && v <= 100)) errors.push(`${where}: repeat 1..100`); walk(s.steps, `${where}.steps`); }
    });
  };
  walk(plan?.steps, "steps");
  return errors;
}

// Flatten repeats and turn drags into small pointer moves (about one per 16 ms), so input looks like a hand.
export function expand(steps, out = []) {
  for (const s of steps) {
    const k = kindOf(s);
    if (k === "repeat") { for (let i = 0; i < s.repeat; i++) expand(s.steps, out); continue; }
    if (k === "drag") {
      const pts = s.drag, ms = s.ms ?? 300, moves = Math.max(2, Math.round(ms / 16));
      out.push({ op: "down", at: pts[0] });
      for (let m = 1; m <= moves; m++) {
        const t = (m / moves) * (pts.length - 1), seg = Math.min(Math.floor(t), pts.length - 2), f = t - seg;
        const [a, b] = [pts[seg], pts[seg + 1]];
        out.push({ op: "move", at: [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], afterMs: ms / moves });
      }
      out.push({ op: "up" });
      continue;
    }
    if (k === "keys") { for (const key of s.keys) out.push({ op: "press", key, holdMs: 0 }, { op: "wait", ms: s.gapMs ?? 80 }); continue; }
    if (k === "press") { out.push({ op: "press", key: s.press, holdMs: s.holdMs ?? 0 }); continue; }
    out.push({ op: k, value: s[k], ...(s.label ? { label: s.label } : {}), ...(s.timeoutMs ? { timeoutMs: s.timeoutMs } : {}) });
  }
  return out;
}

// Canvas fraction -> page pixels.
export const toPixels = (at, box) => [box.x + at[0] * box.width, box.y + at[1] * box.height];
