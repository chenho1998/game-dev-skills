---
name: game-perf-measurement
description: Measure and improve game performance (frame time, load time, bundle or build size, server tick) without fooling yourself. A 7-question checklist before trusting any number, the order to try fixes in, and a one-change-at-a-time hillclimb loop with a decision log. Adapted from poteto's pstack. Use before claiming a game got faster or slower, and when chasing a frame-rate or load-time target.
---

# Game performance measurement

## Before measuring

- Write the claim you expect to ship: "p95 frame time 22 ms → 14 ms on the city scene, mid-range Android, 60 s drive". The checklist tests that sentence.
- Fix the **scene and workload**: same map, same number of players/cars/particles, same camera path, scripted input or a recorded replay. A hand-played run is not repeatable.
- Pick the metric players feel: p95 or p99 frame time (not average FPS), time to first playable frame, download size, input-to-response latency, server tick ms.
- Test where players play: a real phone or the slowest target, release build, production flags. Desktop dev builds lie.
- Note what else is running on the machine; close it or alternate runs so both sides see the same noise.

## The 7 questions

1. **Why not double?** Name the limiter: CPU main thread, GPU fill rate, draw calls, garbage collection, physics, network, asset decode. Profile in a separate run (Chrome Performance panel, `renderer.info`, Spector.js, Unity Profiler/Frame Debugger), because profilers slow the game.
2. **Was it tuned?** Both sides as players run them: release/minified build, same quality settings, same resolution and pixel ratio, same device. Comparing a dev build with a prod build compares configs, not code.
3. **Did it break limits?** Do the arithmetic. Removing a system that takes 10% of the frame can make the frame at most ~11% faster. A result past the limit measured something else (a cache, a culled scene, a skipped step).
4. **Did it error?** Check the console, missing textures, failed loads, physics bodies that never spawned. An empty scene is fast.
5. **Does it reproduce?** At least 5 runs per side, alternating A/B/A/B. Report median and range. A gap smaller than run-to-run spread is "no measurable difference".
6. **Does it matter?** Report the micro gain as a share of the whole frame or the whole load. Shaving 0.2 ms off a 30 ms frame doesn't fix stutter.
7. **Did it even happen?** Confirm the work ran inside the timed region: the scene was visible, the objects rendered, the shader compiled, the assets were really loaded (not served from a warm cache when you claim cold start).

Report: verdict first (faster, slower, no measurable difference, inconclusive), then the number with unit, run count, range and limiter. Call it inconclusive if you can't name the limiter, a side was untuned, or questions 4 and 7 weren't checked.

## Fix order (cheapest first, stop when the target is met)

1. **Don't do it.** Remove work nothing uses: hidden objects still updating, offscreen particles, unused postprocessing passes.
2. **Don't do it again.** Cache: reuse materials and geometries, pool bullets and coins, bake lighting, pre-build BVH.
3. **Do less.** Instancing, LOD, fewer bones, smaller textures, lower shadow resolution, fewer physics substeps.
4. **Do it later.** Lazy-load levels and audio, stream assets after first playable frame.
5. **Do it when they're not looking.** Compile shaders and decode textures during loading screens or menus.
6. **Do it concurrently.** Web workers for pathfinding or BVH builds, Unity Jobs/Burst, async asset loading.
7. **Do it cheaper.** Simpler shaders, compressed textures (KTX2), meshopt geometry, cheaper colliders.

## Hillclimb loop (for a target, not a one-off fix)

1. Pick a workload that reproduces the complaint, one metric, the direction that is better, and a stop rule with a floor ("p95 under 16.7 ms and at least 10 attempts").
2. Build the measurement harness (a scripted camera path or replay plus a script that prints the metric, error count and work count), prove it can tell a heavy scene from a light one, then freeze it.
3. Record the baseline and a green run of the tests/playtest that must keep passing.
4. Keep `decision.tsv` (gitignored): id, hypothesis, change, before, after, delta, tests, kept/reverted, note.
5. One change per attempt, named mechanism ("instance the 400 street lamps, they are 400 draw calls"). Measure, run the gate, keep only if it beats noise and nothing broke; otherwise revert it fully. One commit per kept change.
6. On a plateau, switch category, combine near misses, or try something bolder before stopping. Don't loosen the stop rule to finish.

Report: metric and target, baseline → final with % change, attempts kept vs reverted, one line per kept fix, and the next idea worth trying.

Related: `performance-optimization` (frame budget basics), `react-three-fiber` (performance scaling), `gltf-transform`, `unity-build-size`.
