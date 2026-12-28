// Headless tick test: drive a tree with a scripted world and check exactly what it did.
import assert from "node:assert/strict";
import { action, condition, cooldown, selector, sequence, sequenceMem, timeout, traced } from "./bt.ts";
import { choose, inverse, linear, logistic, quad, type Option } from "./utility.ts";

type BB = { time: number; hp: number; seesPlayer: boolean; dist: number; ammo: number; log: string[] };
const bb: BB = { time: 0, hp: 100, seesPlayer: false, dist: 20, ammo: 3, log: [] };
const trace: string[] = [];

const moveTo = action<BB>("chase", {
  start: b => b.log.push("chase:start"),
  update: (b, dt) => { b.dist = Math.max(0, b.dist - 10 * dt); return b.dist <= 2 ? "success" : "running"; },
  stop: b => b.log.push("chase:stop"),
});
const shoot = action<BB>("shoot", { update: b => { if (b.ammo <= 0) return "failure"; b.ammo--; b.log.push("bang"); return "success"; } });
const patrol = action<BB>("patrol", { start: b => b.log.push("patrol:start"), update: () => "running", stop: b => b.log.push("patrol:stop") });
const fleeAct = action<BB>("flee", { start: b => b.log.push("flee:start"), update: () => "running", stop: b => b.log.push("flee:stop") });

const tree = selector<BB>("root",
  sequence("flee when hurt", condition("hp<30", b => b.hp < 30), fleeAct),
  sequence("attack",
    condition("sees player", b => b.seesPlayer),
    traced(trace, timeout(3, moveTo)),
    cooldown(1, shoot, b => b.time)),
  patrol,
);

const run = (seconds: number, dt = 0.1) => { for (let t = 0; t < seconds - 1e-9; t += dt) { bb.time += dt; tree.tick(bb, dt); } };

run(0.5);                                  // nothing seen: patrols
bb.seesPlayer = true; run(1.2);            // chase 18 m at 10 m/s (needs ~1.8 s), then shoots
assert.ok(bb.log.includes("patrol:stop"), "patrol halted when attack took over");
run(1.5);
const bangs = bb.log.filter(x => x === "bang").length;
assert.ok(bangs >= 1 && bangs <= 2, `cooldown limits shots, got ${bangs}`);
bb.hp = 20; run(0.3);                      // hurt: flee pre-empts attack
assert.equal(bb.log.filter(x => x === "flee:start").length, 1);
bb.hp = 100; bb.seesPlayer = false; run(0.2);
assert.ok(bb.log.at(-1) === "patrol:start" && bb.log.includes("flee:stop"), `flee halted, back to patrol: ${bb.log.join(" ")}`);
console.log("tree log:", bb.log.join(" | "));

// timeout: a chase that can't finish gives up after 3 s and halts the chase
bb.seesPlayer = true; bb.dist = 1000; bb.log.length = 0; run(3.3);
assert.ok(bb.log.includes("chase:stop"), "timeout halted the chase");
console.log("timeout:", bb.log.join(" | "));

// sequenceMem: earlier steps don't run again while a later one is running
let opened = 0, walked = 0;
const door = sequenceMem<BB>("door",
  action("walk", { update: () => (++walked >= 3 ? "success" : "running") }),
  action("open", { update: () => (++opened >= 2 ? "success" : "running") }));
const results = Array.from({ length: 4 }, () => door.tick(bb, 0.1));
assert.deepEqual(results, ["running", "running", "running", "success"]);
assert.equal(walked, 3, "walk was not ticked again while open was running");

// Utility: a delivery rider picks the next job
type W = { hunger: number; battery: number; orderDistKm: number; tipRm: number };
const opts: Option<W>[] = [
  { name: "take order", considerations: [
    { name: "close", input: w => w.orderDistKm / 10, curve: inverse },
    { name: "tip", input: w => w.tipRm / 10, curve: linear(0.8, 0.2) },
    { name: "battery ok", input: w => w.battery, curve: logistic(0.2, 20) }] },
  { name: "charge", considerations: [{ name: "low battery", input: w => w.battery, curve: x => quad(3)(1 - x) }] },
  { name: "eat", weight: 0.9, considerations: [{ name: "hungry", input: w => w.hunger, curve: quad(2) }] },
];
assert.equal(choose(opts, { hunger: 0.2, battery: 0.9, orderDistKm: 2, tipRm: 5 }).pick, "take order");
assert.equal(choose(opts, { hunger: 0.2, battery: 0.08, orderDistKm: 2, tipRm: 5 }).pick, "charge");
assert.equal(choose(opts, { hunger: 0.95, battery: 0.9, orderDistKm: 9, tipRm: 0 }).pick, "eat");
// hysteresis: a near tie keeps the current choice
const tie = { hunger: 0.75, battery: 0.9, orderDistKm: 3, tipRm: 3 };   // eat 0.506 vs take order 0.450
const fresh = choose(opts, tie), sticky = choose(opts, tie, "take order");
console.log("near tie:", fresh.scores.map(s => `${s.name} ${s.score.toFixed(3)}`).join(", "), "-> fresh pick", fresh.pick, "| already taking an order keeps", sticky.pick);
assert.equal(fresh.pick, "eat"); assert.equal(sticky.pick, "take order");
assert.equal(choose(opts, { ...tie, hunger: 0.9 }, "take order").pick, "eat", "a clear winner still takes over");
console.log("ALL PASS");
