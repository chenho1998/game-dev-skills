import assert from "node:assert/strict";
import { validate, expand, toPixels } from "./plan.mjs";
import fs from "node:fs";

const good = JSON.parse(fs.readFileSync(new URL("./example-plan.json", import.meta.url)));
assert.deepEqual(validate(good), []);
const steps = expand(good.steps);
const counts = steps.reduce((m, s) => ((m[s.op] = (m[s.op] ?? 0) + 1), m), {});
console.log("example plan expands to", steps.length, "steps:", JSON.stringify(counts));
assert.equal(counts.shot, 2); assert.equal(counts.expect, 3);
const moves = steps.filter(s => s.op === "move");
assert.deepEqual(moves.at(-1).at.map(v => +v.toFixed(6)), [0.8, 0.75], "drag ends on the last point");
assert.ok(moves.every(m => m.at[0] >= 0.2 && m.at[0] <= 0.8));

const bad = { url: "localhost:5173", steps: [{ click: [1.4, 0.2] }, { tap: [0.5, 0.5] }, { shot: "../x" }, { repeat: 0, steps: [] }, { jump: 1 }] };
const errs = validate(bad);
console.log("bad plan errors:\n - " + errs.join("\n - "));
assert.equal(errs.length, 7);
assert.deepEqual(toPixels([0.5, 0.25], { x: 10, y: 20, width: 800, height: 400 }), [410, 120]);
console.log("ALL PASS");
