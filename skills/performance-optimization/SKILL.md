---
name: performance-optimization
description: Make a game run smoothly - frame budgets, finding whether the CPU or the GPU is the limit, reading the profiler in Unity and the browser, cutting draw calls (instancing, batching, atlases), stopping garbage-collection hitches, pooling, LODs and culling, physics and AI costs, mobile heat, plus frame_stats.py to turn a recorded run into p95, 1% lows and repeating-hitch detection. Use when a game stutters, runs below target fps, or heats up phones.
---

# Performance optimization

How to measure without fooling yourself (fixed scene, one change at a time, a decision log) is in `game-perf-measurement`. This skill is what to look at and what to change.

## The budget

| Target | Frame budget |
|---|---|
| 30 fps | 33.3 ms |
| 60 fps | 16.7 ms |
| 90 fps (VR) | 11.1 ms |
| 120 fps | 8.3 ms |

Plan to use about 80% of it on the weakest target device; phones slow down when they get hot, so a game that just makes 60 fps for one minute drops after five. Split the budget roughly: gameplay + physics + AI 30%, rendering submission 30%, GPU work in parallel, UI and audio the rest.

## Recording a run: `frame_stats.py`

Record frame times on the device, in a fixed scene with scripted input, then:
```bash
python frame_stats.py frames.json --target-fps 60 --skip 3
python frame_stats.py after.json --previous before.json      # did the change help?
```
Input is a JSON list (or `{ "frames": [...] }`) or a CSV with one time per line. `frame_recorder.ts` records a browser run and downloads `frames.json` (F8 to stop). From Unity, log `Time.unscaledDeltaTime * 1000` per frame to a file in a development build, or export from the Profiler.

It reports average fps, median/95th/99th percentile frame time, the "1% low" fps, hitches (frames over twice the budget) with when they happened, and whether hitches **repeat at a steady interval**. Exit 1 if the 95th percentile is more than 10% over budget or hitches exceed 0.5% of frames.

Tested 28 Dec 2026 on synthetic runs: a run with a 48 ms spike every 2.5 s averaged a healthy-looking 59.3 fps, but the tool showed 24 hitches, a 1% low of 25.6 fps and "hitches repeat about every 2.52 s" (the signature of garbage collection). A clean run passed. The first version failed the clean run because browser frame timestamps jitter by about a millisecond; it now allows 10% slack.

## CPU or GPU?

| Test | If the frame time changes a lot | Then you're |
|---|---|---|
| Lower the render resolution (or shrink the browser window a lot) | yes | GPU bound by pixels (fill rate, post-processing, overdraw) |
| Cut the number of objects drawn (hide half the city) | yes | CPU bound by draw calls, or GPU by vertices |
| Pause gameplay updates but keep rendering | yes | CPU bound by game code, physics or AI |

Unity: the Profiler's CPU timeline shows *Gfx.WaitForPresent* / *WaitForTargetFPS* when the CPU waits for the GPU (GPU bound). Web: Chrome DevTools Performance panel; a long main-thread task per frame means CPU; `renderer.info.render.calls` and `.triangles` in three.js tell you the draw load.

## Draw calls and state changes

Each draw call costs CPU. Rough limits per frame: ~100–200 on low-end phones and web, 1,000+ on desktop.
- **Instancing**: one mesh drawn many times in one call (trees, cars, coins). three.js `InstancedMesh` (or drei `<Instances>`); Unity *Enable GPU Instancing* on the material, or `Graphics.RenderMeshInstanced`.
- **Batching**: Unity's SRP Batcher (on by default in URP) makes many draws cheap if they share a shader; static batching for level geometry that never moves.
- **Fewer materials**: atlas textures so props share one material; trim sheets for buildings (`blender-uv-pbr-baking`).
- **Merge static meshes** on the web (`BufferGeometryUtils.mergeGeometries`, or `gltf-transform join`) for scenery that never moves individually.
- **Culling**: frustum culling is automatic; add occlusion culling in dense cities (Unity Occlusion Culling bake), a draw distance with fog, and LODs (`blender-game-qa` → `make_lods.py`).

## GPU cost

- Resolution: render at a lower scale on phones (`renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5))` on the web; URP *Render Scale* 0.7–0.85 on mobile) and keep UI sharp.
- Post-processing is per pixel: bloom, depth of field, SSAO are expensive on phones. Offer a quality setting and default low on mobile (`postprocessing`).
- Overdraw: big transparent particles and UI layers stacked on top of each other. Fewer, smaller, opaque where possible.
- Shadows: one shadow-casting light, short shadow distance, low cascade count on mobile; bake lighting for static scenes.
- Shader compiles cause first-time hitches: warm up shaders on the loading screen (Unity *ShaderVariantCollection.WarmUp*; three.js `renderer.compile(scene, camera)`).

## Garbage-collection hitches

Steady spikes every few seconds = garbage collection. Find what allocates every frame:
- Unity: Profiler → *GC Alloc* column, sort descending. Common causes: string building in `Update`, LINQ, `foreach` over non-List collections, lambdas capturing variables, `GetComponents` returning arrays, physics queries without `NonAlloc` (`unity-csharp-scripting`). Turn on *Incremental GC* in Player Settings to spread the cost.
- Web: Chrome DevTools → Memory → *Allocation sampling* while playing. Common causes: `new THREE.Vector3()` in `useFrame` (reuse module-level temp vectors), array spread and `map` in hot loops, closures created per frame, strings for UI every frame.
- **Pool** objects that spawn and die often (`pool.ts`: pre-warm at load, reset on release; Unity: `UnityEngine.Pool.ObjectPool<T>`).

## Game code, physics, AI

- Don't update what the player can't see at full rate: AI at 5–10 Hz, far-away animation at lower rate (Unity *Animator Culling Mode*), off-screen particles paused.
- Spatial structures for "who's near me" questions (a grid or BVH: `three-mesh-bvh`), never all-pairs loops over every car and pedestrian.
- Physics: fewer, simpler colliders (boxes and spheres over mesh colliders), a sensible fixed timestep (50 Hz), sleeping bodies, layer matrix trimmed (`unity-physics`).
- Spread work across frames (path requests, generation, loading) or move it to a worker / job (`Awaitable.BackgroundThreadAsync`, Web Workers).

## Loading and memory

- Compress textures for the GPU (KTX2/Basis on the web via `gltf-transform`; ASTC on mobile in Unity) so they take less memory and upload faster.
- Load the first playable screen first, stream the rest.
- Watch memory on low-end phones (1–3 GB devices kill apps that grow): unload scenes and textures you've left.

## Mobile heat and battery

Cap the frame rate to what the game needs (`Application.targetFrameRate = 60`, or 30 for slow puzzle games); a menu doesn't need 120 fps. Test a 10–15 minute session on a mid-range Android phone, not only the first minute.

## Order of attack

1. Measure on the weakest target (`game-perf-measurement`).
2. Fix hitches first (players feel them more than a lower steady rate).
3. Then whichever of CPU or GPU is the limit, biggest cost first.
4. Re-measure after every change; keep the log.

Related: `game-perf-measurement`, `unity-build-size`, `three-mesh-bvh`, `gltf-transform`, `blender-game-qa`, `react-three-fiber` (performance scaling), `postprocessing`.
