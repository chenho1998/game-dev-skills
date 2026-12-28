---
name: card-game
description: Build digital card games (party games like Snorefire and Kitten Boom, deckbuilders, duels) on a rules core that stays correct - cards as data, one zone per card, seeded shuffles, an effect interpreter, a stack so players can respond and cancel, triggers, a full log, and bot simulations that check balance and invariants over thousands of games. Tested TypeScript core included. Use when designing card rules, card effects, turn flow or balance.
---

# Card game

## The core idea

Keep the **rules engine** separate from the UI and the network. The engine is a pure state machine: a game state plus actions (`play`, `respond`, `endTurn`) that change it and append to a log. The UI only reads state and sends actions. That gives you replays, undo, bots, online play and tests almost for free.

## Files here (TypeScript, tested)

- `engine.ts`: cards as data (`CardDef` with `ops`), zones (deck, hands, discard, stack), seeded deck with reshuffle, `play`, `resolveStack` (others may respond with reaction cards; last in, first out), triggers (`damaged`, `drew`, `played`), `endTurn` with skips, a log, and `cardCount` for the "no card lost" invariant.
- `rng.ts`: the seeded RNG (same as `procedural-gen`).
- `cards.test.ts`: `node cards.test.ts`.

Tested 28 Dec 2026: the same seed dealt the same hands; Poke → Block → Block resolved so the poke landed; a damage trigger fired once; 2,000 four-player bot games all ended, never lost or created a card, and seat win rates came out 26.4 / 24.1 / 25.0 / 24.4% (median 40 turns).

## Rules that keep a card game correct

**One zone per card.** Every card instance has a `uid` and is in exactly one array (deck, a hand, discard, stack, in play). Moving a card is remove-then-push. Test the total after every action.

**Cards are data, effects are a small set of ops.** `{ op: "damage", who: "target", n: 1 }` instead of a function per card. Ten to fifteen ops (draw, discard, damage, heal, peek, steal, swap hands, counter, skip, extra turn, shuffle back) cover most party games. New cards are new data; new *ops* are a deliberate rules change. Card text is generated from or checked against the ops so the text can't lie.

**A stack for responses.** When a card is played it goes on the stack, then every other player in order gets a chance to respond. A response goes on top. When everyone passes in a row, resolve top-down. A cancel card marks the item below it as cancelled; a cancel of a cancel lets the original through. This one structure handles cancel chains, interrupts and counters without special cases.

**Triggers subscribe to events.** "When you take damage, draw a card" is a trigger listening to `damaged`. Fire triggers from one place, in a fixed order (current player first, then turn order), and guard against loops (a trigger that causes its own event: cap the depth).

**Hidden information belongs to the server.** For online play, clients get only their own hand and public counts. Peek effects send the peeked cards only to that player. The seeded deck order must never reach clients.

**Log everything.** Each action and its result as a line (or event object). Replays, bug reports and "why did I lose?" screens all come from the log.

## Turn flow

1. Start of turn: draw, triggers ("at the start of your turn…").
2. Main phase: play cards (each resolves through the stack).
3. End of turn: hand limit, triggers, pass to the next living player (skips handled in `endTurn`).
Put phase names in the state so the UI can show them and tests can assert them.

## Balance with numbers

- **Deck maths**: with `k` copies of a card in a deck of `N`, the chance it's in an opening hand of `h` is `1 − C(N−k, h) / C(N, h)`. For a party game, the key cards (defence, the big threat) should show up in about 60–80% of opening hands.
- **Power budget**: give each op a cost (damage 1 = 1 point, draw 1 = 0.8, cancel = 1.5…) and keep cards of the same rarity within a band. It's a starting point; simulations correct it.
- **Simulate**: bots that play randomly find rule bugs and seat bias; bots with a simple strategy (always defend when attacked) find dominant cards. Track: win rate per seat (first player advantage), game length, how often each card is played and how often its player wins (a card with a much higher win rate is overpowered), games that never end.
- Party games: target 10–20 minutes, a player out early should not wait long (keep elimination late, or give out players something to do).

## UI notes for card games

- Show what a card will do before it's committed (highlight targets, preview damage), and let the player cancel a targeting choice.
- Animate every zone move (deck → hand, hand → stack → discard) so players can follow; 150–300 ms each, faster when many happen (`web-2d-game-motion`, `game-feel`).
- Show the stack while responses are open ("B can respond: 3 s"), with a timer online.
- Readable at phone size: card name and one line of text, full text on long-press.

## Gotchas

- Shuffle with the game's seeded RNG; `array.sort(() => Math.random() - 0.5)` is biased and unreproducible.
- Reshuffling the discard into the deck must not include cards still on the stack.
- "Choose a card" effects need a rule for an empty hand.
- Simultaneous effects (damage to everyone) need an order; pick turn order and write it in the rules.

Related: `procedural-gen` (seeded RNG, weighted tables), `save-systems` (save the log or the state), `game-ui-ux`, `game-feel`, `ai-behavior-trees-utility-ai` (smarter bots), `game-verification-harness`.
