// A small card game core: cards as data, zones, a seeded deck, an effect interpreter,
// a stack so players can respond, triggers, and a full log. Rules-only; no UI.
import { makeRng, type Rng } from "./rng.ts";

export type Op =
  | { op: "draw"; who: "self" | "target"; n: number }
  | { op: "discard"; who: "self" | "target"; n: number }
  | { op: "damage"; who: "self" | "target" | "all_others"; n: number }
  | { op: "heal"; who: "self"; n: number }
  | { op: "peek"; n: number }                         // look at the top n of the deck
  | { op: "counter" }                                 // cancel the item below this one on the stack
  | { op: "skip_turn" };

export type CardDef = { id: string; name: string; text: string; ops: Op[]; reaction?: boolean; copies: number };
export type Card = { uid: number; def: CardDef };
export type Player = { id: number; name: string; hp: number; hand: Card[]; out: boolean };
export type StackItem = { card: Card; by: number; target?: number; countered: boolean };
export type Trigger = { on: "damaged" | "drew" | "played"; player?: number; run(g: Game, info: Record<string, number>): void };

export type Game = {
  rng: Rng; deck: Card[]; discard: Card[]; players: Player[]; turn: number; skip: boolean;
  stack: StackItem[]; triggers: Trigger[]; log: string[]; seen: Card[]; winner?: number;
};

export function newGame(defs: CardDef[], names: string[], seed: number, startHand = 4, hp = 5): Game {
  const rng = makeRng(seed);
  let uid = 0;
  const deck = rng.shuffle(defs.flatMap(d => Array.from({ length: d.copies }, () => ({ uid: uid++, def: d }))));
  const players = names.map((name, id) => ({ id, name, hp, hand: [] as Card[], out: false }));
  const g: Game = { rng, deck, discard: [], players, turn: 0, skip: false, stack: [], triggers: [], log: [], seen: [] };
  for (let i = 0; i < startHand; i++) for (const p of players) drawCards(g, p, 1);
  g.log.push(`start seed=${seed} deck=${g.deck.length}`);
  return g;
}

// Moving a card = remove from one array, push to another. A card is in exactly one zone.
function drawCards(g: Game, p: Player, n: number) {
  for (let i = 0; i < n; i++) {
    if (g.deck.length === 0) {                       // reshuffle discard into a new deck
      if (g.discard.length === 0) return;
      g.deck = g.rng.shuffle(g.discard); g.discard = [];
      g.log.push("reshuffle");
    }
    p.hand.push(g.deck.pop()!);
  }
  fire(g, "drew", { player: p.id, n });
}

export function play(g: Game, by: number, handIndex: number, target?: number) {
  const p = g.players[by];
  const [card] = p.hand.splice(handIndex, 1);
  if (!card) throw new Error(`${p.name} has no card at ${handIndex}`);
  g.stack.push({ card, by, target, countered: false });
  g.log.push(`${p.name} plays ${card.def.name}${target !== undefined ? ` on ${g.players[target].name}` : ""}`);
  fire(g, "played", { player: by, uid: card.uid });
}

// Before resolving, every other player (in turn order) may respond with a reaction card.
// `respond` is the decision function (a bot or the UI); it returns a hand index or -1.
export function resolveStack(g: Game, respond: (g: Game, player: Player) => number) {
  let passes = 0;
  let i = (g.stack[g.stack.length - 1].by + 1) % g.players.length;
  while (passes < g.players.length - 1) {                       // everyone else passed in a row
    const p = g.players[i];
    const top = g.stack[g.stack.length - 1];
    if (!p.out && p.id !== top.by) {
      const pick = respond(g, p);
      if (pick >= 0 && p.hand[pick]?.def.reaction) { play(g, p.id, pick); passes = 0; i = (p.id + 1) % g.players.length; continue; }
    }
    passes++; i = (i + 1) % g.players.length;
  }
  while (g.stack.length) {                                     // last in, first out
    const item = g.stack.pop()!;
    g.discard.push(item.card);
    if (item.countered) { g.log.push(`  ${item.card.def.name} is cancelled`); continue; }
    for (const op of item.card.def.ops) apply(g, item, op);
  }
  checkWinner(g);
}

function apply(g: Game, item: StackItem, op: Op) {
  const me = g.players[item.by];
  const pick = (who: string): Player[] =>
    who === "self" ? [me] : who === "target" ? (item.target === undefined ? [] : [g.players[item.target]])
      : g.players.filter(p => p.id !== me.id && !p.out);
  switch (op.op) {
    case "draw": for (const p of pick(op.who)) drawCards(g, p, op.n); break;
    case "discard": for (const p of pick(op.who)) for (let i = 0; i < op.n && p.hand.length; i++)
      g.discard.push(p.hand.splice(g.rng.int(0, p.hand.length - 1), 1)[0]); break;
    case "damage": for (const p of pick(op.who)) {
      p.hp -= op.n; g.log.push(`  ${p.name} takes ${op.n} (hp ${p.hp})`);
      fire(g, "damaged", { player: p.id, n: op.n });
      if (p.hp <= 0 && !p.out) { p.out = true; g.log.push(`  ${p.name} is out`); }
    } break;
    case "heal": me.hp += op.n; break;
    case "peek": g.seen = g.deck.slice(-op.n).reverse(); break;
    case "counter": { const below = g.stack[g.stack.length - 1]; if (below) below.countered = true; } break;
    case "skip_turn": g.skip = true; break;
  }
}

function fire(g: Game, on: Trigger["on"], info: Record<string, number>) {
  for (const t of [...g.triggers]) if (t.on === on && (t.player === undefined || t.player === info.player)) t.run(g, info);
}

function checkWinner(g: Game) {
  const alive = g.players.filter(p => !p.out);
  if (alive.length === 1 && g.winner === undefined) { g.winner = alive[0].id; g.log.push(`${alive[0].name} wins`); }
}

export function endTurn(g: Game) {
  const n = g.players.length;
  let next = g.turn;
  for (let step = 0; step < (g.skip ? 2 : 1); step++) do next = (next + 1) % n; while (g.players[next].out);
  g.skip = false; g.turn = next;
  drawCards(g, g.players[next], 1);
}

// Invariant for tests: every card is in exactly one place.
export function cardCount(g: Game) {
  return g.deck.length + g.discard.length + g.stack.length + g.players.reduce((a, p) => a + p.hand.length, 0);
}
