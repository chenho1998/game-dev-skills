// Grid level generators with a connectivity check. 0 = wall, 1 = floor.
import { makeRng, type Rng } from "./rng.ts";

export type Grid = { w: number; h: number; cells: Uint8Array };
export type Room = { x: number; y: number; w: number; h: number };

const grid = (w: number, h: number): Grid => ({ w, h, cells: new Uint8Array(w * h) });
const at = (g: Grid, x: number, y: number) => g.cells[y * g.w + x];
const set = (g: Grid, x: number, y: number, v: number) => { g.cells[y * g.w + x] = v; };

// A. Rooms and corridors: place non-overlapping rooms, join each to the previous with an L corridor.
export function roomsAndCorridors(seed: number, w = 48, h = 32, tries = 60, minSize = 4, maxSize = 9) {
  const rng = makeRng(seed);
  const g = grid(w, h);
  const rooms: Room[] = [];
  for (let i = 0; i < tries; i++) {
    const r = { w: rng.int(minSize, maxSize), h: rng.int(minSize, maxSize), x: 0, y: 0 };
    r.x = rng.int(1, w - r.w - 2); r.y = rng.int(1, h - r.h - 2);
    const hits = rooms.some(o => r.x <= o.x + o.w && r.x + r.w >= o.x && r.y <= o.y + o.h && r.y + r.h >= o.y); // 1-cell gap
    if (hits) continue;
    rooms.push(r);
    carveRoom(g, r);
    if (rooms.length > 1) corridor(g, center(rooms[rooms.length - 2]), center(r), rng);
  }
  return { grid: g, rooms };
}

// B. BSP: split the map into leaves, one room per leaf, join sibling subtrees. Rooms spread evenly.
export function bsp(seed: number, w = 48, h = 32, minLeaf = 10) {
  const rng = makeRng(seed);
  const g = grid(w, h);
  const rooms: Room[] = [];
  const split = (x: number, y: number, lw: number, lh: number): Room => {
    const canV = lw >= minLeaf * 2, canH = lh >= minLeaf * 2;
    if (!canV && !canH) {
      const rw = rng.int(Math.min(4, lw - 2), lw - 2), rh = rng.int(Math.min(4, lh - 2), lh - 2);
      const r = { x: x + rng.int(1, lw - rw - 1), y: y + rng.int(1, lh - rh - 1), w: rw, h: rh };
      carveRoom(g, r); rooms.push(r);
      return r;
    }
    const vertical = canV && (!canH || lw > lh || (lw === lh && rng.chance(0.5)));
    let a: Room, b: Room;
    if (vertical) {
      const cut = rng.int(minLeaf, lw - minLeaf);
      a = split(x, y, cut, lh); b = split(x + cut, y, lw - cut, lh);
    } else {
      const cut = rng.int(minLeaf, lh - minLeaf);
      a = split(x, y, lw, cut); b = split(x, y + cut, lw, lh - cut);
    }
    corridor(g, center(a), center(b), rng);
    return rng.chance(0.5) ? a : b;
  };
  split(0, 0, w, h);
  return { grid: g, rooms };
}

// C. Caves: random fill + cellular smoothing, then keep only the biggest connected cave.
// Some seeds leave a tiny cave; reject those and retry from a derived seed (still deterministic).
export function caves(seed: number, w = 48, h = 32, fill = 0.47, steps = 5, minFloor = 0.3) {
  let attempt = 0, out = cavesOnce(seed, w, h, fill, steps);
  while (floorRatio(out) < minFloor && attempt < 20) out = cavesOnce(makeRng(seed).fork(`retry${++attempt}`).int(0, 2 ** 31), w, h, fill, steps);
  return { grid: out, rooms: [] as Room[], attempts: attempt + 1 };
}

function cavesOnce(seed: number, w: number, h: number, fill: number, steps: number): Grid {
  const rng = makeRng(seed);
  let g = grid(w, h);
  for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) set(g, x, y, rng.chance(fill) ? 0 : 1);
  for (let s = 0; s < steps; s++) {
    const n = grid(w, h);
    for (let y = 1; y < h - 1; y++) for (let x = 1; x < w - 1; x++) {
      let walls = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) if (at(g, x + dx, y + dy) === 0) walls++;
      set(n, x, y, walls >= 5 ? 0 : 1); // the "4-5 rule"
    }
    g = n;
  }
  const regions = floodRegions(g);
  regions.sort((a, b) => b.length - a.length);
  for (const r of regions.slice(1)) for (const i of r) g.cells[i] = 0; // fill small pockets
  return g;
}

export function floodRegions(g: Grid): number[][] {
  const seen = new Uint8Array(g.cells.length);
  const out: number[][] = [];
  for (let i = 0; i < g.cells.length; i++) {
    if (g.cells[i] !== 1 || seen[i]) continue;
    const region: number[] = [], stack = [i];
    seen[i] = 1;
    while (stack.length) {
      const c = stack.pop()!; region.push(c);
      const x = c % g.w, y = (c / g.w) | 0;
      for (const [nx, ny] of [[x + 1, y], [x - 1, y], [x, y + 1], [x, y - 1]]) {
        if (nx < 0 || ny < 0 || nx >= g.w || ny >= g.h) continue;
        const j = ny * g.w + nx;
        if (g.cells[j] === 1 && !seen[j]) { seen[j] = 1; stack.push(j); }
      }
    }
    out.push(region);
  }
  return out;
}

export const floorRatio = (g: Grid) => g.cells.reduce((a, c) => a + c, 0) / g.cells.length;
export const toText = (g: Grid) =>
  Array.from({ length: g.h }, (_, y) => Array.from({ length: g.w }, (_, x) => (at(g, x, y) ? "." : "#")).join("")).join("\n");

function carveRoom(g: Grid, r: Room) {
  for (let y = r.y; y < r.y + r.h; y++) for (let x = r.x; x < r.x + r.w; x++) set(g, x, y, 1);
}
function center(r: Room): [number, number] { return [r.x + (r.w >> 1), r.y + (r.h >> 1)]; }
function corridor(g: Grid, [ax, ay]: [number, number], [bx, by]: [number, number], rng: Rng) {
  const horizFirst = rng.chance(0.5);
  const hline = (y: number, x0: number, x1: number) => { for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) set(g, x, y, 1); };
  const vline = (x: number, y0: number, y1: number) => { for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) set(g, x, y, 1); };
  if (horizFirst) { hline(ay, ax, bx); vline(bx, ay, by); } else { vline(ax, ay, by); hline(by, ax, bx); }
}
