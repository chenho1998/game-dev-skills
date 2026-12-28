// Utility AI: score every option 0..1 from considerations, multiply, pick the best (with hysteresis).

export type Curve = (x: number) => number; // input already normalised to 0..1
export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const linear = (slope = 1, shift = 0): Curve => x => clamp01(slope * x + shift);
export const inverse: Curve = x => clamp01(1 - x);
export const quad = (k = 2): Curve => x => clamp01(x) ** k;          // matters only near the top
export const logistic = (mid = 0.5, steep = 10): Curve => x => 1 / (1 + Math.exp(-steep * (x - mid))); // a soft threshold

export type Consideration<C> = { name: string; input(c: C): number; curve: Curve };
export type Option<C> = { name: string; weight?: number; considerations: Consideration<C>[] };

// Multiplying many factors drags scores down; this compensation keeps 3- and 6-factor options comparable.
export function score<C>(o: Option<C>, c: C): number {
  const n = o.considerations.length;
  if (n === 0) return 0;
  let s = 1;
  for (const k of o.considerations) {
    s *= clamp01(k.curve(clamp01(k.input(c))));
    if (s === 0) return 0;
  }
  const mod = 1 - 1 / n;
  s = s + (1 - s) * mod * s;       // compensation factor
  return s * (o.weight ?? 1);
}

// Pick the best option, but keep the current one unless another beats it by `stickiness` (stops flip-flopping).
export function choose<C>(options: Option<C>[], c: C, current?: string, stickiness = 0.1) {
  const scored = options.map(o => ({ name: o.name, score: score(o, c) })).sort((a, b) => b.score - a.score);
  const best = scored[0];
  const cur = scored.find(s => s.name === current);
  const pick = cur && cur.score > 0 && best.score < cur.score + stickiness ? cur : best;
  return { pick: pick.name, scores: scored };
}
