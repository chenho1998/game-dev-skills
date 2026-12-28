// A small behaviour tree with a typed blackboard. Statuses: "success" | "failure" | "running".
// Nodes are plain objects; running children are resumed next tick, and aborted branches get halt().

export type Status = "success" | "failure" | "running";
export interface Node<B> { name: string; tick(bb: B, dt: number): Status; halt?(bb: B): void; }

// Leaves
export const condition = <B>(name: string, test: (bb: B) => boolean): Node<B> =>
  ({ name, tick: bb => (test(bb) ? "success" : "failure") });

// An action that may take several ticks. start() once, update() each tick until it returns a final status.
export function action<B>(name: string, step: { start?(bb: B): void; update(bb: B, dt: number): Status; stop?(bb: B): void }): Node<B> {
  let active = false;
  return {
    name,
    tick(bb, dt) {
      if (!active) { step.start?.(bb); active = true; }
      const s = step.update(bb, dt);
      if (s !== "running") active = false;
      return s;
    },
    halt(bb) { if (active) { step.stop?.(bb); active = false; } },
  };
}

// Composites
// sequence: children in order, fail on the first failure. "Reactive": it starts from the first child on
// every tick, so conditions are re-checked while a later action runs (flee stops as soon as hp recovers).
// An action that's already running just continues (it keeps its own state); if an earlier child now
// fails, the running one gets halt().
export function sequence<B>(name: string, ...kids: Node<B>[]): Node<B> {
  let running = -1;
  return {
    name,
    tick(bb, dt) {
      for (let k = 0; k < kids.length; k++) {
        const s = kids[k].tick(bb, dt);
        if (s === "success") continue;
        if (running !== -1 && running !== k) kids[running].halt?.(bb);
        running = s === "running" ? k : -1;
        return s;
      }
      running = -1;
      return "success";
    },
    halt(bb) { if (running !== -1) kids[running].halt?.(bb); running = -1; },
  };
}

// sequenceMem: resumes at the running child without re-checking earlier ones. Use for scripted steps
// where earlier steps must not run again ("walk to the door, open it, walk through").
export function sequenceMem<B>(name: string, ...kids: Node<B>[]): Node<B> {
  let i = 0;
  return {
    name,
    tick(bb, dt) {
      for (; i < kids.length; i++) {
        const s = kids[i].tick(bb, dt);
        if (s === "running") return "running";
        if (s === "failure") { i = 0; return "failure"; }
      }
      i = 0; return "success";
    },
    halt(bb) { kids[i]?.halt?.(bb); i = 0; },
  };
}

// selector (fallback) re-checked from the top every tick, so a higher-priority branch can take over
// ("reactive"): when it does, the branch that was running gets halt().
export function selector<B>(name: string, ...kids: Node<B>[]): Node<B> {
  let running = -1;
  return {
    name,
    tick(bb, dt) {
      for (let k = 0; k < kids.length; k++) {
        const s = kids[k].tick(bb, dt);
        if (s === "failure") continue;
        if (running !== -1 && running !== k) kids[running].halt?.(bb); // a higher (or other) branch won
        running = s === "running" ? k : -1;
        return s;
      }
      if (running !== -1) { kids[running].halt?.(bb); running = -1; }
      return "failure";
    },
    halt(bb) { if (running !== -1) kids[running].halt?.(bb); running = -1; },
  };
}

// Decorators
export const invert = <B>(child: Node<B>): Node<B> => ({
  name: `not ${child.name}`, halt: child.halt,
  tick(bb, dt) { const s = child.tick(bb, dt); return s === "running" ? s : s === "success" ? "failure" : "success"; },
});

export function cooldown<B>(seconds: number, child: Node<B>, now: (bb: B) => number): Node<B> {
  let readyAt = -Infinity;
  return {
    name: `cooldown ${seconds}s ${child.name}`, halt: child.halt,
    tick(bb, dt) {
      if (now(bb) < readyAt) return "failure";
      const s = child.tick(bb, dt);
      if (s === "success") readyAt = now(bb) + seconds;
      return s;
    },
  };
}

export function timeout<B>(seconds: number, child: Node<B>): Node<B> {
  let t = 0;
  return {
    name: `timeout ${seconds}s ${child.name}`,
    tick(bb, dt) {
      t += dt;
      if (t > seconds) { child.halt?.(bb); t = 0; return "failure"; }
      const s = child.tick(bb, dt);
      if (s !== "running") t = 0;
      return s;
    },
    halt(bb) { child.halt?.(bb); t = 0; },
  };
}

// Trace for debugging: wrap any node to log its status each tick.
export const traced = <B>(log: string[], n: Node<B>): Node<B> => ({
  name: n.name, halt: n.halt && (bb => { log.push(`${n.name}:halt`); n.halt!(bb); }),
  tick(bb, dt) { const s = n.tick(bb, dt); log.push(`${n.name}:${s}`); return s; },
});
