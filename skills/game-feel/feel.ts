// Game feel helpers, engine-neutral: screen shake from trauma, hit-stop, springs for squash and stretch,
// and frame-rate-independent smoothing. Feed them real (unscaled) seconds.

// Smooth noise in -1..1 without a library: a few sines at unrelated rates. Smooth, never repeats visibly.
const wobble = (t: number, k: number) =>
  (Math.sin(t * (13.1 + k)) * 0.5 + Math.sin(t * (29.7 + 2 * k) + k) * 0.3 + Math.sin(t * (51.3 + 3 * k) + 2 * k) * 0.2);

// Trauma: hits add 0..1, it decays linearly; shake = trauma^2 so small hits stay subtle and big ones punch.
export class Shake {
  trauma = 0; private t = 0; maxOffset: number; maxAngleDeg: number; decayPerSec: number;
  constructor(maxOffset = 0.4, maxAngleDeg = 3, decayPerSec = 1.4) {
    this.maxOffset = maxOffset; this.maxAngleDeg = maxAngleDeg; this.decayPerSec = decayPerSec;
  }
  add(amount: number) { this.trauma = Math.min(1, this.trauma + amount); }
  update(dt: number) {
    this.t += dt;
    this.trauma = Math.max(0, this.trauma - this.decayPerSec * dt);
    const s = this.trauma * this.trauma;
    return { x: this.maxOffset * s * wobble(this.t, 1), y: this.maxOffset * s * wobble(this.t, 2), angleDeg: this.maxAngleDeg * s * wobble(this.t, 3) };
  }
}

// Hit-stop: freeze (or slow) the game for a few frames on impact. Overlapping hits extend, never stack.
export class HitStop {
  private until = 0; private now = 0;
  trigger(seconds: number) { this.until = Math.max(this.until, this.now + seconds); }
  // returns the time scale to use for gameplay this frame (0 while frozen)
  update(realDt: number, frozenScale = 0) { this.now += realDt; return this.now < this.until ? frozenScale : 1; }
}

// Damped spring toward a target: for squash/stretch, UI pops, camera follow with overshoot.
// zeta < 1 overshoots (bouncy), 1 = no overshoot; freq in Hz.
export class Spring {
  v = 0; x: number; target: number; freq: number; zeta: number;
  constructor(x = 1, target = 1, freq = 6, zeta = 0.35) { this.x = x; this.target = target; this.freq = freq; this.zeta = zeta; }
  kick(velocity: number) { this.v += velocity; }
  update(dt: number) {                    // semi-implicit Euler with substeps: stable at low frame rates
    const steps = Math.max(1, Math.ceil(dt / (1 / 240)));
    const h = dt / steps, w = 2 * Math.PI * this.freq;
    for (let i = 0; i < steps; i++) {
      this.v += (-2 * this.zeta * w * this.v - w * w * (this.x - this.target)) * h;
      this.x += this.v * h;
    }
    return this.x;
  }
}
// Keep volume: stretch y by s, squash x and z by 1/sqrt(s).
export const squash = (s: number) => ({ x: 1 / Math.sqrt(s), y: s, z: 1 / Math.sqrt(s) });

// Frame-rate-independent "lerp toward": same feel at 30, 60 or 144 fps. halfLife = seconds to close half the gap.
export const approach = (current: number, target: number, halfLife: number, dt: number) =>
  target + (current - target) * Math.pow(2, -dt / halfLife);
