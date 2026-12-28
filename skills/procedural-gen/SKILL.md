---
name: procedural-gen
description: Procedural generation for games that stays fair and reproducible - seeded random numbers (never Math.random for anything that must replay), weighted tables and shuffle bags, rooms-and-corridors, BSP and cave generators, noise for terrain, and a seed sweep test that proves every seed is playable. TypeScript files included and tested. Use for daily runs, roguelike levels, loot, endless runners, city blocks, or any content made by code.
---

# Procedural generation

The rule that matters most: **generated content must be reproducible from a seed, and every seed must be playable.** Reproducible means a player can share a seed, you can reproduce a bug, and a daily challenge is the same for everyone. Playable means you prove it with a sweep over many seeds, not by looking at three.

## Files here (TypeScript, no dependencies)

- `rng.ts`: `makeRng(seed)` (mulberry32) with `int`, `float`, `chance`, `pick`, `shuffle`, `fork(label)` and `state()`; `hashString(text)` to turn a date or code into a seed; `makeTable(weights)`; `makeBag(items)`.
- `dungeon.ts`: `roomsAndCorridors`, `bsp`, `caves` (with reject-and-retry), `floodRegions`, `floorRatio`, `toText`.
- `sweep.test.ts`: the seed sweep. `node sweep.test.ts` (Node 22.18+ runs TypeScript directly; older: `npx tsx`).

Tested 28 Dec 2026: the sweep pinned the first outputs for seed 12345, the 70/25/5 table came within 1% over 100,000 rolls, and all three generators were deterministic and fully connected over 500 seeds each. The first run **failed**: cave seed 6 produced a cave covering only 20% of the map. The fix (reject and regenerate from a derived seed) is in `caves`, and the sweep shows 104 of 500 seeds need it. That's the point of the sweep: the bad seed would have shipped.

## Seeds

```ts
import { makeRng, hashString } from "./rng.ts";
const daily = makeRng(hashString(new Date().toISOString().slice(0, 10)));   // same level for everyone today
const layout = daily.fork("layout"), loot = daily.fork("loot");
```
- One stream per system (`fork`). If loot and layout share a stream, adding one more chest changes every room after it.
- Store the seed (and `state()` for mid-run saves), not the generated content, unless the content was edited by the player.
- Don't consume random numbers inside rendering or frame-rate-dependent code; the count differs per machine.
- Pin a few outputs in a test. Changing the generator later then fails loudly instead of quietly changing every shared seed.
- Unity: `new System.Random(seed)` is fine on one machine but its sequence isn't guaranteed across .NET versions; for shared seeds, port `makeRng` (it's 10 lines). `UnityEngine.Random.InitState` is global state, shared with every other system.

## Picking things

- **Weighted table** for drops and spawns: `makeTable({ coin: 70, gem: 25, star: 5 })`. Keep weights in data, not in `if` chains.
- **Bag** when streaks would feel unfair (tetromino pieces, which customer comes next, which hazard): every item appears once per bag.
- **Pity / bad-luck protection** for rare rewards: raise the rare weight after each miss, reset on a hit.
- Weighted picks with conditions (no two hard sections in a row): filter the candidates first, then roll on what's left.

## Level generators: which one

| Generator | Looks like | Use for |
|---|---|---|
| Rooms and corridors | rooms of different sizes joined by L-shaped halls | classic dungeons, office floors |
| BSP | rooms spread evenly across the map | when every part of the map should be used |
| Cellular caves | organic blobs | caves, forests, islands (a 2D noise threshold is similar) |
| Random walk ("drunkard") | twisty paths | mines, river beds; cheap and always connected |
| Wave Function Collapse | follows tile adjacency rules learned from a sample | towns, roads, pipes with strict tile rules |
| Hand-made chunks + rules | designed pieces stitched together | endless runners, street sections (Tapau Run), platformers: most control, best quality |

For most of Chen's games the last row is the right answer: designers build 20–40 chunks, code picks the next chunk from a weighted table filtered by rules (difficulty, no repeats in the last 3, matching entry and exit lanes).

## Noise for terrain

Value or Perlin/simplex noise gives smooth random height. Layer several octaves: `h = Σ noise(p × 2^i) × 0.5^i` for i = 0..4 (fractal Brownian motion). Raise to a power to flatten valleys; subtract a radial falloff for islands. Libraries: `simplex-noise` (npm, MIT) on the web, `Mathf.PerlinNoise` in Unity (2D only, same everywhere). Seed noise by offsetting the input (`noise(x + seedOffset, y)`) or with the library's seeded constructor.

## The seed sweep: what to check

Run every generator over hundreds of seeds in a test (it takes seconds) and assert:
1. **Determinism**: generating twice gives identical output.
2. **Connectivity**: one floor region (flood fill), or a path from start to exit (BFS/A*).
3. **Bounds**: floor ratio, room count, path length, enemy count within a range; no open edges.
4. **Fairness**: the start isn't next to a hazard; the key is reachable before the locked door; difficulty rises as designed.
5. **Distribution**: tables hit their weights over many rolls.

Print the worst seed for each check, look at it (`toText` or a quick PNG), and keep failing seeds as regression tests.

## Gotchas

- `Math.random()` anywhere in generation makes every bug unreproducible.
- Floating-point order changes results across platforms only in heavy math; integer grids and the RNG above are identical everywhere.
- "Random" doesn't mean "interesting": add rules (a landmark per area, a rest after a hard part) and check them in the sweep.
- Generation inside a frame causes hitches: generate the next chunk ahead of time, or across frames.

Related: `blender-procedural-kits` (scatter and modular pieces in Blender), `game-ai` (A* for path checks), `game-verification-harness`, `card-game` (seeded shuffles).
