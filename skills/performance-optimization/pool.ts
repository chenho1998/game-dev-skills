// Object pool: reuse instead of create/destroy in hot loops (bullets, coins, cars, particles).
export class Pool<T> {
  private free: T[] = []; private make: () => T; private reset: (t: T) => void;
  active = 0; created = 0;
  constructor(make: () => T, reset: (t: T) => void, prewarm = 0) {
    this.make = make; this.reset = reset;
    for (let i = 0; i < prewarm; i++) { this.free.push(make()); this.created++; } // pay at load, not mid-game
  }
  get(): T { this.active++; if (this.free.length) return this.free.pop()!; this.created++; return this.make(); }
  release(t: T) { this.reset(t); this.active--; this.free.push(t); }       // reset velocity, timers, listeners
}
