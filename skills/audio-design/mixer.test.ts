import assert from "node:assert/strict";
import { sliderToGain, admit, vary, type Voice } from "./mixer.ts";

// Slider: 0 is silence, 1 is unity, half travel is clearly quieter but audible (-30 dB), steps feel even.
assert.equal(sliderToGain(0), 0); assert.equal(sliderToGain(1), 1);
const db = (g: number) => 20 * Math.log10(g);
assert.ok(Math.abs(db(sliderToGain(0.5)) + 30) < 1e-9);
const steps = [0.2, 0.4, 0.6, 0.8, 1].map(s => db(sliderToGain(s)));
const diffs = steps.slice(1).map((v, i) => v - steps[i]);
assert.ok(diffs.every(d => Math.abs(d - 12) < 1e-9), "every 20% of travel is +12 dB");
console.log("slider dB at 20/40/60/80/100%:", steps.map(v => v.toFixed(0)).join(", "), "| linear gain 0.5 would be only", db(0.5).toFixed(1), "dB");

// Voice limits: 4 coin sounds max; a 5th steals the oldest same-or-lower priority one.
const v = (id: number, priority: number, startedAt: number): Voice => ({ id, sound: "coin", priority, startedAt });
const four = [v(1, 0, 0.1), v(2, 0, 0.2), v(3, 5, 0.05), v(4, 0, 0.3)];
assert.equal(admit(four, { sound: "coin", priority: 0, startedAt: 1 }, 4).steal?.id, 1);
assert.equal(admit([v(1, 5, 0), v(2, 5, 0), v(3, 5, 0), v(4, 5, 0)], { sound: "coin", priority: 0, startedAt: 1 }, 4).play, false, "low priority can't steal");
assert.equal(admit(four.slice(0, 3), { sound: "coin", priority: 0, startedAt: 1 }, 4).steal, undefined);

// Variation: never the same clip twice in a row; pitch within +-80 cents.
let seed = 3; const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
let last = -1, repeats = 0, minR = 9, maxR = 0;
for (let i = 0; i < 5000; i++) { const p = vary(3, last, rand); if (p.index === last) repeats++; last = p.index; minR = Math.min(minR, p.rate); maxR = Math.max(maxR, p.rate); }
assert.equal(repeats, 0); assert.ok(minR >= 2 ** (-80 / 1200) && maxR <= 2 ** (80 / 1200));
console.log(`variation: 5000 plays, 0 repeats, rate ${minR.toFixed(3)}-${maxR.toFixed(3)}`);
console.log("ALL PASS");
