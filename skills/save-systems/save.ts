// Versioned saves for web games: plain data, migrations, checksum, atomic-ish write with a backup slot.
// Works with localStorage, IndexedDB wrappers, or a file API: anything with get/set/remove strings.

export interface Store { get(key: string): string | null; set(key: string, value: string): void; remove(key: string): void; }

export type SaveV3 = {
  version: 3;
  savedAt: string;                // ISO time
  player: { name: string; coins: number; level: number };
  unlocked: string[];             // stable ids, never array indexes or object references
  settings: { music: number; sfx: number; lang: "en" | "ms" | "zh" };
  seed: number;                   // the run's RNG seed (procedural-gen), not the generated level
};
export const CURRENT = 3;

// Each migration turns version n into n+1. Pure functions: never read the game's live state.
const migrations: Record<number, (old: any) => any> = {
  1: (v1) => ({ ...v1, version: 2, unlocked: v1.unlockedIds ?? [], unlockedIds: undefined }),        // renamed field
  2: (v2) => ({ ...v2, version: 3, settings: { lang: "en", ...v2.settings }, seed: v2.seed ?? 0 }),  // new fields with defaults
};

export function fresh(name = "Rider"): SaveV3 {
  return { version: 3, savedAt: new Date(0).toISOString(), player: { name, coins: 0, level: 1 }, unlocked: [],
           settings: { music: 0.8, sfx: 0.8, lang: "en" }, seed: 0 };
}

function checksum(text: string): string {     // detects truncation and hand edits, not cheating
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 0x01000193) >>> 0;
  return h.toString(16).padStart(8, "0");
}

export function encode(save: SaveV3): string {
  const body = JSON.stringify(save);
  return JSON.stringify({ sum: checksum(body), body });
}

export type LoadResult = { save: SaveV3; from: "main" | "backup" | "fresh"; migratedFrom?: number; problems: string[] };

export function decode(text: string): { save?: SaveV3; migratedFrom?: number; problem?: string } {
  let outer: any;
  try { outer = JSON.parse(text); } catch { return { problem: "not JSON (truncated write?)" }; }
  if (typeof outer?.body !== "string" || checksum(outer.body) !== outer.sum) return { problem: "checksum mismatch" };
  let data: any;
  try { data = JSON.parse(outer.body); } catch { return { problem: "body not JSON" }; }
  const start = data?.version;
  if (typeof start !== "number") return { problem: "no version" };
  if (start > CURRENT) return { problem: `save is from a newer game version (${start})` };  // don't destroy it
  while (data.version < CURRENT) {
    const step = migrations[data.version];
    if (!step) return { problem: `no migration from version ${data.version}` };
    data = step(data);
  }
  const problem = validate(data);
  return problem ? { problem } : { save: data as SaveV3, migratedFrom: start < CURRENT ? start : undefined };
}

function validate(d: any): string | undefined {
  if (typeof d.player?.name !== "string") return "player.name missing";
  if (!Number.isFinite(d.player?.coins) || d.player.coins < 0) return "coins invalid";
  if (!Array.isArray(d.unlocked)) return "unlocked not a list";
  return undefined;
}

// Write the new save to a temp key, keep the previous good save as backup, then swap.
// A crash between steps leaves at least one readable copy.
export function write(store: Store, slot: string, save: SaveV3) {
  const text = encode({ ...save, savedAt: new Date().toISOString() });
  store.set(`${slot}.tmp`, text);
  const prev = store.get(slot);
  if (prev && decode(prev).save) store.set(`${slot}.bak`, prev);
  store.set(slot, text);
  store.remove(`${slot}.tmp`);
}

export function load(store: Store, slot: string): LoadResult {
  const problems: string[] = [];
  for (const [key, from] of [[slot, "main"], [`${slot}.tmp`, "main"], [`${slot}.bak`, "backup"]] as const) {
    const text = store.get(key);
    if (text == null) continue;
    const r = decode(text);
    if (r.save) return { save: r.save, from, migratedFrom: r.migratedFrom, problems };
    problems.push(`${key}: ${r.problem}`);
    if (r.problem?.startsWith("save is from a newer")) return { save: fresh(), from: "fresh", problems }; // keep the file, play fresh in memory
  }
  return { save: fresh(), from: "fresh", problems };
}

// Autosave at most every `minGapMs`, and always on important moments (end of delivery, quit, tab hidden).
export function throttled(fn: () => void, minGapMs = 5000) {
  let last = -Infinity, pending = false;
  return {
    request(now: number) { if (now - last >= minGapMs) { last = now; pending = false; fn(); } else pending = true; },
    flush(now: number) { if (pending) { last = now; pending = false; fn(); } },
  };
}
