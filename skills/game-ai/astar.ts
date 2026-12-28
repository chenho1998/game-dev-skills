// A* on any graph, plus a grid adapter. No dependencies.

export type Graph<N> = {
  neighbors(n: N): Iterable<[N, number]>; // [next node, step cost > 0]
  heuristic(a: N, goal: N): number;       // must never overestimate the real remaining cost
  key(n: N): string | number;             // unique id for a node
};

export function astar<N>(g: Graph<N>, start: N, goal: N, maxExpand = 100_000): { path: N[]; cost: number; expanded: number } | null {
  const open = new MinHeap<N>();
  const gScore = new Map<string | number, number>();
  const came = new Map<string | number, N>();
  const goalKey = g.key(goal);
  gScore.set(g.key(start), 0);
  open.push(start, g.heuristic(start, goal));
  const closed = new Set<string | number>();
  let expanded = 0;
  while (open.size) {
    const cur = open.pop()!;
    const ck = g.key(cur);
    if (closed.has(ck)) continue; // a stale duplicate from an earlier, worse push
    closed.add(ck);
    if (ck === goalKey) {
      const path = [cur];
      for (let k = ck; came.has(k); ) { const p = came.get(k)!; path.push(p); k = g.key(p); }
      return { path: path.reverse(), cost: gScore.get(ck)!, expanded };
    }
    if (++expanded > maxExpand) return null; // give up: unreachable or too far for this frame
    const base = gScore.get(ck)!;
    for (const [nb, step] of g.neighbors(cur)) {
      const nk = g.key(nb), t = base + step;
      if (t < (gScore.get(nk) ?? Infinity)) {
        gScore.set(nk, t); came.set(nk, cur);
        open.push(nb, t + g.heuristic(nb, goal)); // duplicates allowed; stale ones are skipped above
      }
    }
  }
  return null;
}

// Grid: walkable(x, y) decides blocking; cost(x, y) >= 1 lets mud or roads cost more.
export function gridGraph(w: number, h: number, walkable: (x: number, y: number) => boolean,
                          opts: { diagonal?: boolean; cost?: (x: number, y: number) => number } = {}): Graph<[number, number]> {
  const cost = opts.cost ?? (() => 1);
  const dirs = opts.diagonal
    ? [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]]
    : [[1, 0], [-1, 0], [0, 1], [0, -1]];
  const ok = (x: number, y: number) => x >= 0 && y >= 0 && x < w && y < h && walkable(x, y);
  return {
    key: ([x, y]) => y * w + x,
    *neighbors([x, y]) {
      for (const [dx, dy] of dirs) {
        const nx = x + dx, ny = y + dy;
        if (!ok(nx, ny)) continue;
        if (dx && dy && (!ok(x + dx, y) || !ok(x, y + dy))) continue; // no corner cutting
        yield [[nx, ny], cost(nx, ny) * (dx && dy ? Math.SQRT2 : 1)];
      }
    },
    heuristic: opts.diagonal
      ? ([ax, ay], [bx, by]) => { const dx = Math.abs(ax - bx), dy = Math.abs(ay - by); return dx + dy + (Math.SQRT2 - 2) * Math.min(dx, dy); } // octile
      : ([ax, ay], [bx, by]) => Math.abs(ax - bx) + Math.abs(ay - by), // Manhattan
  };
}

class MinHeap<T> {
  private items: { v: T; p: number }[] = [];
  get size() { return this.items.length; }
  push(v: T, p: number) {
    const a = this.items; a.push({ v, p });
    for (let i = a.length - 1; i > 0; ) { const j = (i - 1) >> 1; if (a[j].p <= a[i].p) break; [a[i], a[j]] = [a[j], a[i]]; i = j; }
  }
  pop(): T | undefined {
    const a = this.items; if (!a.length) return undefined;
    const top = a[0].v, last = a.pop()!;
    if (a.length) {
      a[0] = last;
      for (let i = 0; ; ) {
        const l = 2 * i + 1, r = l + 1; let m = i;
        if (l < a.length && a[l].p < a[m].p) m = l;
        if (r < a.length && a[r].p < a[m].p) m = r;
        if (m === i) break; [a[i], a[m]] = [a[m], a[i]]; i = m;
      }
    }
    return top;
  }
}
