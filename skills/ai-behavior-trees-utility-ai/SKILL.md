---
name: ai-behavior-trees-utility-ai
description: Behaviour trees and utility AI for game characters - statuses and the tick, reactive vs memory sequences, selectors that let a higher-priority branch take over and halt the running one, decorators (cooldown, timeout, invert), blackboards, utility scoring with response curves and stickiness, and a headless tick test. Tested TypeScript library included, small enough to port to C#. Use when an NPC or enemy needs priorities and fallbacks, or picks the best of many actions.
---

# Behaviour trees and utility AI

## Behaviour trees in five rules

1. Every node returns **success**, **failure** or **running** each tick. Running means "still working, tick me again".
2. **Selector** (fallback): try children in priority order; the first that doesn't fail wins. Re-check from the top every tick, so "flee when hurt" can interrupt "attack" at once.
3. **Sequence**: children in order; stop at the first failure. Two kinds:
   - *reactive* (`sequence`): re-checks earlier conditions every tick. Use when conditions guard an action ("sees player" → chase → shoot).
   - *memory* (`sequenceMem`): resumes at the running child. Use for scripted steps that must not repeat ("walk to door → open → walk through").
4. When a branch loses control, its running action must be **halted** (stop the walk, cancel the animation, release the attack token). Forgetting halts is the most common BT bug: the enemy keeps its "running" state and two actions fight.
5. Leaves are small: a **condition** answers instantly; an **action** starts, runs over ticks, and can be stopped.

State the tree reads and writes lives on a **blackboard** (a typed object: target, last seen position, hp, ammo, time). Nodes don't talk to each other directly.

## Files here (TypeScript, tested)

- `bt.ts`: `condition`, `action({ start, update, stop })`, `sequence` (reactive), `sequenceMem`, `selector` (reactive, halts the branch it replaces), `invert`, `cooldown`, `timeout`, `traced` (logs every status for debugging).
- `utility.ts`: response curves (`linear`, `inverse`, `quad`, `logistic`), `score` (multiplies considerations with a compensation so options with more factors aren't punished), `choose` (best option with stickiness).
- `bt.test.ts`: `node bt.test.ts`, a headless tick test that drives a tree with a scripted world.

Tested 28 Dec 2026: patrol was halted when the player was seen; the chase finished and the cooldown held shots to the expected count; flee took over at low hp and stopped (with halt) when hp came back; a chase that could never finish was halted by `timeout` after 3 s; `sequenceMem` didn't re-run its finished step. The first version used a memory sequence for "flee when hurt", and the test caught that the enemy never stopped fleeing because hp was never re-checked. That's why `sequence` is reactive by default.

## Example tree (enemy guard)

```ts
const tree = selector<BB>("root",
  sequence("flee when hurt", condition("hp<30", b => b.hp < 30), flee),
  sequence("attack", condition("sees player", b => b.seesPlayer), timeout(3, chase), cooldown(1, shoot, b => b.time)),
  sequence("investigate", condition("heard noise", b => b.noise != null), goTo(b => b.noise!.at), lookAround),
  patrol,
);
// every 0.1-0.2 s, or every frame for the player's direct opponent:
tree.tick(blackboard, dt);
```
Tick AI at 5–10 Hz for most agents and stagger them; the player can't see the difference and it costs a tenth as much.

## Utility AI

Each option gets considerations; each consideration maps an input to 0..1 through a curve; the option's score is the product (times an optional weight); pick the highest.

```ts
const options: Option<World>[] = [
  { name: "take order", considerations: [
      { name: "close",      input: w => w.orderDistKm / 10, curve: inverse },
      { name: "tip",        input: w => w.tipRm / 10,       curve: linear(0.8, 0.2) },   // never fully zero
      { name: "battery ok", input: w => w.battery,          curve: logistic(0.2, 20) }] }, // soft cut-off at 20%
  { name: "charge", considerations: [{ name: "low battery", input: w => w.battery, curve: x => quad(3)(1 - x) }] },
  { name: "eat", weight: 0.9, considerations: [{ name: "hungry", input: w => w.hunger, curve: quad(2) }] },
];
const { pick, scores } = choose(options, world, currentChoice, 0.1);
```
- Normalise every input to 0..1 with a clear meaning (distance / max distance).
- Curve shapes carry the design: `quad` only matters near the top (hunger), `logistic` is a soft threshold (battery), `inverse` prefers small values (distance).
- A zero anywhere vetoes the option. Use that for hard rules ("no ammo → can't shoot"), and add a floor (`linear(0.8, 0.2)`) where you don't want a veto.
- **Stickiness**: keep the current choice unless another beats it by a margin, or agents flip between two options every tick. In the test, a rider already taking an order kept it when eating scored 0.506 vs 0.450, but switched when hunger rose further.
- Show scores in a debug overlay; tuning utility AI blind doesn't work.

Utility picks *what*; a small tree or FSM does *how* (move, wait, play animation). Villagers, customers, delivery riders and sims are utility's sweet spot; tight combat is usually a tree or FSM.

## Porting to Unity

The same structure ports to plain C# classes (no MonoBehaviour per node): `abstract class Node { abstract Status Tick(Blackboard bb, float dt); virtual void Halt(Blackboard bb) {} }`. One MonoBehaviour per agent holds the tree and the blackboard and ticks it from `Update` on a timer. Unity's own *Behavior* package offers a graph editor if designers need one; keep the same rules (reactive conditions, halts).

## Gotchas

- Trees that are all sequences of conditions become unreadable: if you have more than ~20 nodes, split into subtrees with names, or move choice to utility.
- Running actions that never finish freeze a branch forever: wrap them in `timeout`.
- Side effects in conditions (a condition that also moves) make traces lie. Conditions only read.
- Randomness in decisions should come from the game's seeded RNG (`procedural-gen`) so bugs replay.

Related: `game-ai` (when to use which model, senses, steering, A*), `unity-navmesh`, `game-verification-harness` (deterministic tests).
