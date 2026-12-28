// State machine, senses and steering for game agents. Engine-neutral; Vec is {x, y}.
export type Vec = { x: number; y: number };
const sub = (a: Vec, b: Vec) => ({ x: a.x - b.x, y: a.y - b.y });
const len = (v: Vec) => Math.hypot(v.x, v.y);
const scale = (v: Vec, s: number) => ({ x: v.x * s, y: v.y * s });
const norm = (v: Vec) => { const l = len(v) || 1; return { x: v.x / l, y: v.y / l }; };

// --- Finite state machine: each state has enter/update/exit; transitions are requested, applied once per tick.
export type State<C> = { enter?(c: C): void; update(c: C, dt: number, timeInState: number): string | void; exit?(c: C): void };
export class Fsm<C> {
  current: string; private pending: string | null = null; timeInState = 0; readonly log: string[] = [];
  private states: Record<string, State<C>>; private ctx: C;
  constructor(states: Record<string, State<C>>, start: string, ctx: C) {
    this.states = states; this.ctx = ctx;
    this.current = start; states[start].enter?.(ctx);
  }
  request(next: string) { if (next !== this.current) this.pending = next; } // outside events (got hit)
  tick(dt: number) {
    this.timeInState += dt;
    const wanted = this.states[this.current].update(this.ctx, dt, this.timeInState);
    const next = this.pending ?? (wanted || null); // outside requests win over the state's own wish
    this.pending = null;
    if (next && next !== this.current) {
      if (!this.states[next]) throw new Error(`no state ${next}`);
      this.states[this.current].exit?.(this.ctx);
      this.log.push(`${this.current}->${next}`);
      this.current = next; this.timeInState = 0;
      this.states[next].enter?.(this.ctx);
    }
  }
}

// --- Sight: range + cone + line of sight. Hearing: events posted by gameplay, not polled.
export function canSee(eye: Vec, facing: Vec, target: Vec, range: number, fovDeg: number, blocked: (a: Vec, b: Vec) => boolean) {
  const to = sub(target, eye), d = len(to);
  if (d > range) return false;
  if (d > 0.001) {
    const cos = (to.x * facing.x + to.y * facing.y) / (d * (len(facing) || 1));
    if (cos < Math.cos((fovDeg * Math.PI) / 360)) return false;
  }
  return !blocked(eye, target);
}
export type Noise = { at: Vec; loudness: number; time: number; kind: string };
export class Hearing {
  private noises: Noise[] = [];
  post(n: Noise) { this.noises.push(n); }
  heardBy(ear: Vec, now: number, memory = 3): Noise | undefined { // loudness = radius it carries
    this.noises = this.noises.filter(n => now - n.time <= memory);
    return this.noises.filter(n => len(sub(n.at, ear)) <= n.loudness).sort((a, b) => b.time - a.time)[0];
  }
}

// --- Steering: each behaviour returns a desired velocity change. Divide by a response time (~0.1-0.3 s)
// to get an acceleration, then combine by priority under a max-acceleration budget.
export const seek = (pos: Vec, vel: Vec, target: Vec, maxSpeed: number) => sub(scale(norm(sub(target, pos)), maxSpeed), vel);
export function arrive(pos: Vec, vel: Vec, target: Vec, maxSpeed: number, slowRadius: number) {
  const to = sub(target, pos), d = len(to);
  const speed = d < slowRadius ? maxSpeed * (d / slowRadius) : maxSpeed;
  return sub(scale(norm(to), speed), vel);
}
export const flee = (pos: Vec, vel: Vec, threat: Vec, maxSpeed: number) => scale(seek(pos, vel, threat, maxSpeed), -1);
export function separate(pos: Vec, others: Vec[], radius: number) {
  let f = { x: 0, y: 0 };
  for (const o of others) { const away = sub(pos, o), d = len(away); if (d > 0 && d < radius) f = { x: f.x + away.x / (d * d), y: f.y + away.y / (d * d) }; }
  return f;
}
// Priority: spend the force budget on the most important behaviour first (avoid > separate > goal).
export function combine(budget: number, ...forces: Vec[]) {
  let total = { x: 0, y: 0 }, left = budget;
  for (const f of forces) {
    if (left <= 0) break;
    const l = len(f), take = Math.min(l, left);
    if (l > 0) total = { x: total.x + (f.x / l) * take, y: total.y + (f.y / l) * take };
    left -= take;
  }
  return total;
}
