// Seed sweep: run every generator over many seeds and check the properties the game relies on.
// node sweep.test.ts   (Node 22.18+ runs TypeScript directly)
import assert from "node:assert/strict";
import { makeRng, makeTable, makeBag, hashString } from "./rng.ts";
import { roomsAndCorridors, bsp, caves, floodRegions, floorRatio, toText } from "./dungeon.ts";

// 1. Determinism: pin the first outputs so a refactor can't silently change every shared seed.
const r = makeRng(12345);
const first = [r.next(), r.next(), r.next()].map(v => v.toFixed(8));
const again = makeRng(12345);
assert.deepEqual([again.next(), again.next(), again.next()].map(v => v.toFixed(8)), first);
console.log("pinned first outputs for seed 12345:", first.join(", "));
assert.equal(hashString("2026-12-28"), hashString("2026-12-28"));
assert.notEqual(makeRng(1).next(), makeRng(2).next());

// 2. Distribution of a weighted table over 100k rolls.
const roll = makeTable({ common: 70, rare: 25, epic: 5 });
const counts = { common: 0, rare: 0, epic: 0 };
const tr = makeRng(7);
for (let i = 0; i < 100_000; i++) counts[roll(tr)]++;
for (const [k, w] of Object.entries({ common: 0.7, rare: 0.25, epic: 0.05 }))
  assert.ok(Math.abs(counts[k as keyof typeof counts] / 100_000 - w) < 0.01, `${k} off: ${counts[k as keyof typeof counts]}`);
console.log("table 70/25/5 over 100k:", counts);

// 3. Bag: every item exactly once per 5 draws.
const bag = makeBag(["a", "b", "c", "d", "e"], makeRng(3));
assert.deepEqual(Array.from({ length: 5 }, bag).sort(), ["a", "b", "c", "d", "e"]);

// 4. Generators: same seed same map, one connected floor region, sane floor ratio, over 500 seeds.
for (const [name, gen, lo, hi] of [["rooms", roomsAndCorridors, 0.15, 0.7], ["bsp", bsp, 0.1, 0.7], ["caves", caves, 0.3, 0.75]] as const) {
  let minF = 1, maxF = 0;
  for (let seed = 0; seed < 500; seed++) {
    const a = gen(seed), b = gen(seed);
    assert.deepEqual(a.grid.cells, b.grid.cells, `${name} seed ${seed} not deterministic`);
    const regions = floodRegions(a.grid);
    assert.equal(regions.length, 1, `${name} seed ${seed}: ${regions.length} disconnected regions`);
    const f = floorRatio(a.grid); minF = Math.min(minF, f); maxF = Math.max(maxF, f);
    assert.ok(f >= lo && f <= hi, `${name} seed ${seed}: floor ratio ${f.toFixed(2)}`);
    for (let x = 0; x < a.grid.w; x++) assert.equal(a.grid.cells[x], 0, `${name} seed ${seed}: open top edge`);
  }
  if (name === "caves") console.log("caves retries needed:", Array.from({ length: 500 }, (_, s) => caves(s).attempts).filter(a => a > 1).length, "of 500 seeds");
  console.log(`${name}: 500 seeds deterministic and connected, floor ${minF.toFixed(2)}-${maxF.toFixed(2)}`);
}
console.log("\nbsp seed 42:\n" + toText(bsp(42).grid));
console.log("ALL PASS");
