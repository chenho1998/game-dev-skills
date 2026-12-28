import assert from "node:assert/strict";
import { astar, gridGraph } from "./astar.ts";
import { Fsm, canSee, Hearing, arrive, combine, separate } from "./agents.ts";

// A* on a map with a wall and a gap
const map = [
  "S....#....",
  ".###.#.##.",
  ".#...#..#.",
  ".#.###..#.",
  ".#......#G",
];
const W = map[0].length, H = map.length;
const walk = (x: number, y: number) => map[y][x] !== "#";
const r4 = astar(gridGraph(W, H, walk), [0, 0], [9, 4])!;
assert.ok(r4, "path exists");
for (const [x, y] of r4.path) assert.ok(walk(x, y));
console.log(`4-way path cost ${r4.cost}, ${r4.path.length} cells, expanded ${r4.expanded}`);

// Admissibility self-test: on random grids, A* cost equals Dijkstra's (heuristic 0).
let checked = 0, aExp = 0, dExp = 0;
let seed = 1; const rand = () => ((seed = (seed * 1103515245 + 12345) % 2 ** 31) / 2 ** 31);
for (let t = 0; t < 300; t++) {
  const g = Array.from({ length: 20 }, () => Array.from({ length: 20 }, () => rand() > 0.28));
  g[0][0] = g[19][19] = true;
  for (const diagonal of [false, true]) {
    const graph = gridGraph(20, 20, (x, y) => g[y][x], { diagonal, cost: (x, y) => ((x * 7 + y * 3) % 5 === 0 ? 3 : 1) });
    const a = astar(graph, [0, 0], [19, 19]);
    const d = astar({ ...graph, heuristic: () => 0 }, [0, 0], [19, 19]);
    assert.equal(!!a, !!d);
    if (a && d) { assert.ok(Math.abs(a.cost - d.cost) < 1e-9, `A* not optimal on grid ${t}`); aExp += a.expanded; dExp += d.expanded; checked++; }
  }
}
assert.ok(aExp < dExp);
console.log(`admissibility: A* matched Dijkstra on ${checked} solvable random grids, expanding ${Math.round(100 * aExp / dExp)}% as many nodes`);
assert.equal(astar(gridGraph(3, 1, (x) => x !== 1), [0, 0], [2, 0]), null, "blocked returns null");

// FSM: patrol -> chase when seen -> search when lost -> patrol
type Ctx = { sees: boolean; t: number };
const ctx: Ctx = { sees: false, t: 0 };
const fsm = new Fsm<Ctx>({
  patrol: { update: c => (c.sees ? "chase" : undefined) },
  chase: { update: c => (c.sees ? undefined : "search") },
  search: { update: (c, _dt, t) => (c.sees ? "chase" : t > 2 ? "patrol" : undefined) },
  stunned: { update: (_c, _dt, t) => (t > 1 ? "patrol" : undefined) },
}, "patrol", ctx);
ctx.sees = true; fsm.tick(0.1); ctx.sees = false; fsm.tick(0.1);
for (let i = 0; i < 25; i++) fsm.tick(0.1);
fsm.request("stunned"); fsm.tick(0.1); for (let i = 0; i < 12; i++) fsm.tick(0.1);
assert.deepEqual(fsm.log, ["patrol->chase", "chase->search", "search->patrol", "patrol->stunned", "stunned->patrol"]);
console.log("fsm:", fsm.log.join(", "));

// Sight cone and line of sight
const wall = (a: { x: number }, b: { x: number }) => Math.min(a.x, b.x) < 5 && Math.max(a.x, b.x) > 5;
assert.equal(canSee({ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 4, y: 1 }, 10, 90, wall), true);
assert.equal(canSee({ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 0, y: 4 }, 10, 90, wall), false, "outside cone");
assert.equal(canSee({ x: 0, y: 0 }, { x: 1, y: 0 }, { x: 8, y: 0 }, 10, 90, wall), false, "behind wall");
const ears = new Hearing(); ears.post({ at: { x: 3, y: 0 }, loudness: 5, time: 0, kind: "horn" });
assert.equal(ears.heardBy({ x: 0, y: 0 }, 1)?.kind, "horn"); assert.equal(ears.heardBy({ x: 0, y: 0 }, 10), undefined, "forgotten");

// Steering: arrive settles on the target without overshooting far
let p = { x: 0, y: 0 }, v = { x: 0, y: 0 }, maxOver = 0;
for (let i = 0; i < 600; i++) {
  const a = arrive(p, v, { x: 10, y: 0 }, 5, 3), response = 0.15;
  const f = combine(40, separate(p, [{ x: 50, y: 50 }], 2), { x: a.x / response, y: a.y / response });
  v = { x: v.x + f.x * (1 / 60), y: v.y + f.y * (1 / 60) }; p = { x: p.x + v.x / 60, y: p.y + v.y / 60 };
  maxOver = Math.max(maxOver, p.x - 10);
}
assert.ok(Math.abs(p.x - 10) < 0.05 && Math.abs(p.y) < 0.01, `arrive ended at ${p.x}`);
console.log(`arrive: ended at x=${p.x.toFixed(3)}, worst overshoot ${maxOver.toFixed(3)}`);
console.log("ALL PASS");
