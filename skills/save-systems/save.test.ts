import assert from "node:assert/strict";
import { decode, encode, fresh, load, throttled, write, type Store } from "./save.ts";

const mem = (): Store & { data: Map<string, string> } => {
  const data = new Map<string, string>();
  return { data, get: k => data.get(k) ?? null, set: (k, v) => void data.set(k, v), remove: k => void data.delete(k) };
};
const wrap = (obj: unknown) => { const body = JSON.stringify(obj); let h = 0x811c9dc5;
  for (let i = 0; i < body.length; i++) h = Math.imul(h ^ body.charCodeAt(i), 0x01000193) >>> 0;
  return JSON.stringify({ sum: h.toString(16).padStart(8, "0"), body }); };

// 1. Round trip
const s = fresh("Aina"); s.player.coins = 120; s.unlocked = ["kapcai", "ebike"]; s.seed = 42;
const back = decode(encode(s)).save!;
assert.deepEqual({ ...back, savedAt: "" }, { ...s, savedAt: "" });

// 2. Migration chain from v1
const v1 = { version: 1, player: { name: "Old", coins: 5, level: 2 }, unlockedIds: ["kapcai"], settings: { music: 0.5, sfx: 1 } };
const m = decode(wrap(v1));
assert.equal(m.migratedFrom, 1);
assert.deepEqual(m.save!.unlocked, ["kapcai"]);
assert.equal(m.save!.settings.lang, "en");
assert.equal(m.save!.settings.music, 0.5, "kept the player's setting");

// 3. Newer version is refused, not destroyed
const st = mem(); st.set("slot1", wrap({ version: 9, player: { name: "Future", coins: 1 } }));
const r = load(st, "slot1");
assert.equal(r.from, "fresh"); assert.match(r.problems[0], /newer/); assert.ok(st.get("slot1"), "file kept");

// 4. Crash safety: every truncation of the main save falls back to the backup
const store = mem();
const good = fresh("Ben"); good.player.coins = 10; write(store, "slot", good);
const better = fresh("Ben"); better.player.coins = 99; write(store, "slot", better);
const full = store.get("slot")!;
let fellBack = 0;
for (let cut = 0; cut < full.length; cut += 7) {
  store.set("slot", full.slice(0, cut));
  const res = load(store, "slot");
  assert.equal(res.from, "backup", `cut at ${cut}`); assert.equal(res.save.player.coins, 10); fellBack++;
}
store.set("slot", full);
assert.equal(load(store, "slot").save.player.coins, 99);
console.log(`truncated main save at ${fellBack} points: always recovered the backup (coins 10)`);

// 5. Hand edit detected
const edited = full.replace('\\"coins\\":99', '\\"coins\\":999999');
assert.notEqual(edited, full); store.set("slot", edited);
assert.equal(load(store, "slot").from, "backup");

// 6. Throttle
let saves = 0; const auto = throttled(() => saves++, 5000);
for (let t = 0; t <= 12000; t += 1000) auto.request(t);
auto.flush(12500);
assert.equal(saves, 4, `expected saves at 0, 5s, 10s and the flush, got ${saves}`);
console.log("ALL PASS");
