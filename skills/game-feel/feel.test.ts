import assert from "node:assert/strict";
import { Shake, HitStop, Spring, approach, squash } from "./feel.ts";

// Shake: small hit stays subtle, big hit is ~11x stronger, gone after decay
const peak = (amount: number) => { const s = new Shake(); s.add(amount); let m = 0;
  for (let i = 0; i < 60; i++) { const o = s.update(1 / 60); m = Math.max(m, Math.hypot(o.x, o.y)); } return m; };
const small = peak(0.3), big = peak(1);
assert.ok(big / small > 6, `big/small ${big / small}`);
const s = new Shake(); s.add(1); for (let i = 0; i < 60; i++) s.update(1 / 60); assert.equal(s.trauma, 0, "decays in under a second");
console.log(`shake peak: trauma 0.3 -> ${small.toFixed(3)}, trauma 1 -> ${big.toFixed(3)} (x${(big / small).toFixed(1)})`);

// Hit-stop: two hits 20 ms apart extend the freeze to the later end, not the sum
const h = new HitStop(); let frozen = 0;
h.trigger(0.08);
for (let i = 0; i < 30; i++) { if (i === 1) h.trigger(0.08); if (h.update(1 / 60) === 0) frozen++; }
assert.ok(frozen >= 5 && frozen <= 6, `frozen frames ${frozen}`);
console.log(`hit-stop: 2 overlapping 80 ms hits froze ${frozen} frames at 60 fps`);

// Spring: overshoots once with zeta 0.35, settles; same result at 30 and 144 fps
const settle = (fps: number) => { const sp = new Spring(1, 1); sp.kick(6); let max = 1;
  for (let t = 0; t < 1.5; t += 1 / fps) max = Math.max(max, sp.update(1 / fps)); return { end: sp.x, max }; };
const a = settle(30), b = settle(144);
assert.ok(Math.abs(a.end - 1) < 0.01 && Math.abs(b.end - 1) < 0.01);
assert.ok(Math.abs(a.max - b.max) < 0.02, `fps changes the feel: ${a.max} vs ${b.max}`);
console.log(`spring: peak ${b.max.toFixed(3)} at 144 fps vs ${a.max.toFixed(3)} at 30 fps, settles to 1`);

// approach(): frame-rate independent
let x30 = 0, x144 = 0;
for (let i = 0; i < 30; i++) x30 = approach(x30, 10, 0.1, 1 / 30);
for (let i = 0; i < 144; i++) x144 = approach(x144, 10, 0.1, 1 / 144);
assert.ok(Math.abs(x30 - x144) < 1e-9, `${x30} vs ${x144}`);
const naive = (fps: number) => { let x = 0; for (let i = 0; i < fps; i++) x += (10 - x) * 0.1; return x; };
console.log(`approach after 1 s: ${x30.toFixed(4)} at 30 and 144 fps; naive lerp(0.1) gives ${naive(30).toFixed(2)} vs ${naive(144).toFixed(2)}`);
const v = squash(1.3); assert.ok(Math.abs(v.x * v.y * v.z - 1) < 1e-9, "volume kept");
console.log("ALL PASS");
