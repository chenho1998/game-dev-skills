---
name: web-3d-game-stack
description: Master skill for building a 3D browser game with Blender + glTF Transform + React Three Fiber + Rapier + postprocessing + three-mesh-bvh. Read first when starting or planning any web 3D game; it says which sub-skill to open for each job.
---

# Web 3D game stack (master skill)

Use when: a 3D game that runs in the browser (itch.io, own site, Steam via Electron/Tauri wrapper). For Unity projects (e.g. Tapau Run) only the Blender and asset-optimisation parts apply.

## The stack and what each piece is for

| Job | Tool | Sub-skill |
|---|---|---|
| Models, levels, animation | Blender (+ Blender MCP so an AI agent can drive it) | `blender-for-games` |
| Shrink models before shipping | glTF Transform | `gltf-transform` |
| Scene, game loop, input, UI | React Three Fiber (R3F) | `react-three-fiber` |
| Keyboard input, cameras, loading screen, instancing, LOD, shadows, labels | drei | `drei-game-helpers` |
| Jumps, collisions, triggers, character movement | Rapier via `@react-three/rapier` | `rapier-physics` |
| Bloom, depth of field, colour grade, "sunset glow" | `postprocessing` via `@react-three/postprocessing` | `postprocessing` |
| Fast raycasts on big static maps (ground snap, line of sight, picking) | three-mesh-bvh | `three-mesh-bvh` |
| Explosions, sparks, fire, trails (particles) | three.quarks | `three-quarks-vfx` |
| Music and sound written in code, adaptive music | Tone.js | `tonejs-game-music` |
| AI-generated props and characters | Hunyuan3D-2 or hosted generators | `ai-3d-asset-generation` |
| AI agent writes the code / drives Blender | Codex CLI, Claude Code, any MCP client | `ai-agent-game-workflow` |
| Agent team, deterministic captures, trailer QA | Claude Code agents + `frame_checks.py` | `agent-3d-studio` |

Not sure this stack is the right one? `game-engine-choice` compares it with PlayCanvas, Babylon.js, Godot, Bevy and Unity.

## Known-good versions (checked Dec 2026)

```bash
npm i three@0.187 @react-three/fiber@^9 @react-three/drei@^10 @react-three/rapier@^2 \
      @react-three/postprocessing@^3 postprocessing three-mesh-bvh zustand
npm i three.quarks quarks.r3f tone    # only if the game uses particles / code-made audio
npm i -D @gltf-transform/cli
```
- `@react-three/fiber` 9.x needs React 19 (peer: react >=19 <19.4).
- `postprocessing` 6.39 needs three >=0.168 and <0.188, and three 0.188 is now `latest` on npm: **pin `three@0.187`** or a plain `npm i three` breaks bloom. three.quarks 0.18 needs three >=0.182, so the working window is 0.182–0.187 (checked 27 Dec 2026).
- three r183+: `THREE.Timer` replaces the deprecated `Clock`; `PCFSoftShadowMap` was removed (falls back to `PCFShadowMap`); `WebGPURenderer` needs `await renderer.init()` before the first frame.
- `@react-three/rapier` 2.x needs fiber ^9 and three >=0.159.

## Pipeline (one asset, end to end)

1. Model in Blender at real-world scale (1 unit = 1 m), origin where the object rests, apply transforms.
2. Name collider meshes and gameplay nodes clearly; put gameplay data in Custom Properties (exported as glTF `extras`).
3. Export `.glb` (Include → Custom Properties on; stash every animation action).
4. `gltf-transform optimize in.glb out.glb --texture-compress webp` — but turn off `--join`/`--flatten` for any model whose named nodes the code needs.
5. Load with drei `useGLTF` (handles Draco and Meshopt decoders) inside `<Suspense>`.
6. Wrap in `<RigidBody>` or give explicit colliders; never use `trimesh` colliders on moving bodies.
7. Add effects last, inside one `<EffectComposer>`, and measure fps on a weak device.

## Architecture rules that prevent most rewrites

- **Game state outside React.** Keep fast state (positions, timers, scores updated every frame) in refs or a zustand store read with `getState()` inside `useFrame`. React state only for things that change UI (menus, HUD numbers updated a few times a second).
- **Mutate in `useFrame`, never `setState` per frame.** Multiply every movement by `delta`.
- **Physics owns physical objects.** Move dynamic bodies with impulses/velocity, kinematic bodies with `setNextKinematicTranslation`; never write `mesh.position` of a physics body.
- **Never create objects in the loop.** Reuse `Vector3`/`Quaternion` scratch objects declared outside the frame callback.
- **Mount once, hide with `visible`.** Mount/unmount recompiles shaders and causes hitches; switch levels behind a loading screen.
- **Budget draw calls:** a few hundred, never above ~1000. Repeated props → instancing (`<Instances>`, `InstancedRigidBodies`, glTF Transform `instance`).
- **Scale quality to the device:** drei `PerformanceMonitor` to drop `dpr` (pixel ratio) and heavy effects when fps falls.

## Ship checklist

- [ ] Every `.glb` run through glTF Transform; total download under ~20 MB for a web game
- [ ] Physics `debug` off, colliders checked with it once
- [ ] Fixed physics timestep (default 1/60), not `"vary"`
- [ ] 60 fps on a mid laptop with effects on; fallback path tested
- [ ] Renderer `antialias: false` when using postprocessing (use SMAA/MSAA in the composer instead)
- [ ] Assets licensed for commercial use (Poly Haven is CC0; check every Sketchfab model's licence)
