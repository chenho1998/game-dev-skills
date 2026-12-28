// Copy of procedural-gen/rng.ts so this folder works on its own.
// Seeded random numbers for games. Same seed -> same sequence, on every browser and in Node.
// Never use Math.random() for anything that must replay (levels, daily runs, replays, netcode).

export type Rng = {
  next(): number;                       // float in [0, 1)
  int(min: number, max: number): number; // integer in [min, max], both included
  float(min: number, max: number): number;
  chance(p: number): boolean;
  pick<T>(items: readonly T[]): T;
  shuffle<T>(items: T[]): T[];           // in place, Fisher-Yates
  fork(label: string): Rng;              // independent stream, e.g. "loot" vs "layout"
  state(): number;                       // save/restore mid-run
};

// mulberry32: 32-bit state, fast, good enough for gameplay (not for security).
export function makeRng(seed: number): Rng {
  let s = seed >>> 0;
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const rng: Rng = {
    next,
    int: (min, max) => min + Math.floor(next() * (max - min + 1)),
    float: (min, max) => min + next() * (max - min),
    chance: (p) => next() < p,
    pick: (items) => {
      if (items.length === 0) throw new Error("pick from empty list");
      return items[Math.floor(next() * items.length)];
    },
    shuffle: (items) => {
      for (let i = items.length - 1; i > 0; i--) {
        const j = Math.floor(next() * (i + 1));
        [items[i], items[j]] = [items[j], items[i]];
      }
      return items;
    },
    fork: (label) => makeRng(hashString(`${s}:${label}`)),
    state: () => s,
  };
  return rng;
}

// Turn any text ("2026-12-28", "level-3", a player's code) into a seed.
export function hashString(text: string): number {
  let h = 2166136261 >>> 0; // FNV-1a
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619) >>> 0;
  return h;
}

// Weighted table: { common: 70, rare: 25, epic: 5 }. Weights need not sum to 100.
export function makeTable<K extends string>(weights: Record<K, number>) {
  const keys = Object.keys(weights) as K[];
  const total = keys.reduce((a, k) => a + Math.max(0, weights[k]), 0);
  if (total <= 0) throw new Error("table has no positive weight");
  return (rng: Rng): K => {
    let roll = rng.next() * total;
    for (const k of keys) {
      roll -= Math.max(0, weights[k]);
      if (roll < 0) return k;
    }
    return keys[keys.length - 1];
  };
}

// "Pity" / bag randomness: every item appears once per bag, so streaks can't happen.
export function makeBag<T>(items: readonly T[], rng: Rng) {
  let bag: T[] = [];
  return (): T => {
    if (bag.length === 0) bag = rng.shuffle([...items]);
    return bag.pop()!;
  };
}
