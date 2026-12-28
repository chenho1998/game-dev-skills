import assert from "node:assert/strict";
import { newGame, play, resolveStack, endTurn, cardCount, type CardDef, type Game, type Player } from "./engine.ts";

const defs: CardDef[] = [
  { id: "poke",  name: "Poke",  text: "Deal 1 to a player.", ops: [{ op: "damage", who: "target", n: 1 }], copies: 14 },
  { id: "roar",  name: "Roar",  text: "Deal 1 to everyone else.", ops: [{ op: "damage", who: "all_others", n: 1 }], copies: 4 },
  { id: "snack", name: "Snack", text: "Heal 1, draw 1.", ops: [{ op: "heal", who: "self", n: 1 }, { op: "draw", who: "self", n: 1 }], copies: 8 },
  { id: "nap",   name: "Nap",   text: "Skip the next player.", ops: [{ op: "skip_turn" }], copies: 4 },
  { id: "block", name: "Block", text: "Reaction: cancel a card.", ops: [{ op: "counter" }], reaction: true, copies: 6 },
];
const TOTAL = defs.reduce((a, d) => a + d.copies, 0);

// 1. Same seed, same game.
const a = newGame(defs, ["A", "B", "C"], 99), b = newGame(defs, ["A", "B", "C"], 99);
assert.deepEqual(a.players.map(p => p.hand.map(c => c.uid)), b.players.map(p => p.hand.map(c => c.uid)));

// 2. Stack: A pokes B, B blocks, A blocks the block -> the poke happens.
const g = newGame(defs, ["A", "B"], 1);
const give = (p: Player, id: string) => { const c = [...g.deck, ...g.discard].find(x => x.def.id === id)!;
  g.deck = g.deck.filter(x => x !== c); g.discard = g.discard.filter(x => x !== c); p.hand.push(c); };
give(g.players[0], "poke"); give(g.players[0], "block"); give(g.players[1], "block");
const hpB = g.players[1].hp;
play(g, 0, g.players[0].hand.findIndex(c => c.def.id === "poke"), 1);
resolveStack(g, (_g, p) => p.hand.findIndex(c => c.def.reaction));   // everyone blocks if they can
assert.equal(g.players[1].hp, hpB - 1, "block of a block lets the poke through");
assert.ok(g.log.some(l => l.includes("Block is cancelled")));
console.log(g.log.slice(-6).join("\n"));

// 3. Trigger: whenever B takes damage, B draws 1.
let drew = 0;
g.triggers.push({ on: "damaged", player: 1, run: (game, info) => { drew += info.n; } });
give(g.players[0], "roar"); play(g, 0, g.players[0].hand.findIndex(c => c.def.id === "roar")); resolveStack(g, () => -1);
assert.equal(drew, 1);
assert.equal(cardCount(g), TOTAL, "no card created or lost");

// 4. Simulate 2,000 bot games: invariants hold, games end, look at seat balance.
function bot(game: Game, p: Player) { return p.hand.findIndex(c => c.def.reaction) >= 0 && game.rng.chance(0.5) ? p.hand.findIndex(c => c.def.reaction) : -1; }
const wins = [0, 0, 0, 0], lengths: number[] = [];
for (let seed = 0; seed < 2000; seed++) {
  const game = newGame(defs, ["P1", "P2", "P3", "P4"], seed);
  let turns = 0;
  while (game.winner === undefined && turns < 400) {
    const me = game.players[game.turn];
    const playable = me.hand.map((c, i) => [c, i] as const).filter(([c]) => !c.def.reaction);
    if (playable.length) {
      const [card, idx] = game.rng.pick(playable);
      const targets = game.players.filter(p => !p.out && p.id !== me.id);
      play(game, me.id, idx, card.def.ops.some(o => "who" in o && o.who === "target") ? game.rng.pick(targets).id : undefined);
      resolveStack(game, bot);
    }
    assert.equal(cardCount(game), TOTAL, `seed ${seed}: card count changed`);
    if (game.winner === undefined) endTurn(game);
    turns++;
  }
  assert.ok(game.winner !== undefined, `seed ${seed}: no winner after 400 turns`);
  wins[game.winner!]++; lengths.push(turns);
}
lengths.sort((x, y) => x - y);
const pct = wins.map(w => ((100 * w) / 2000).toFixed(1) + "%");
console.log(`2000 games: seat win rates ${pct.join(" / ")}; turns median ${lengths[1000]}, 90th ${lengths[1800]}`);
assert.ok(Math.max(...wins) / 2000 < 0.35, "one seat wins far more than 25%");
console.log("ALL PASS");
