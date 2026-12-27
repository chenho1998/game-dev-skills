---
name: react-three-fiber
description: Rules and patterns for writing game code with React Three Fiber (R3F 9, React 19). Use when writing scenes, the game loop, loading models, instancing or tuning performance in a three.js game built with React.
---

# React Three Fiber for games

R3F renders three.js objects as JSX. `<mesh>` = `new THREE.Mesh()`; props map to object properties; `args` are constructor arguments. Version 9 targets React 19.

## Minimal game shell

```jsx
import { Canvas } from '@react-three/fiber'
import { Suspense } from 'react'

export default function Game() {
  return (
    <Canvas shadows dpr={[1, 2]} camera={{ fov: 50, position: [0, 5, 10] }}
            gl={{ antialias: false, powerPreference: 'high-performance' }}>
      <Suspense fallback={null}>
        <Level />
      </Suspense>
    </Canvas>
  )
}
```

## The loop: `useFrame`

```jsx
const ref = useRef()
const tmp = new THREE.Vector3()            // scratch object, created once
useFrame((state, delta) => {
  ref.current.position.x += speed * delta  // frame-rate independent
  ref.current.position.lerp(tmp.set(x, y, z), 1 - Math.exp(-8 * delta)) // smooth follow
})
```
- Mutate refs; never `setState` inside `useFrame`, `setInterval` loops or fast pointer events.
- Use `delta` for every movement; plain `+= 0.1` runs faster on 120 Hz screens.
- Never `new Vector3()` inside the loop (garbage-collector stutter).
- `damp`/`lerp` with `1 - Math.exp(-k * delta)` gives smoothing that is stable at any fps.
- Some updates need flags: `material.needsUpdate = true`, `camera.updateProjectionMatrix()`, `instanceMatrix.needsUpdate = true`.

## State

- Fast state (player position, timers): zustand store, read with `useStore.getState()` inside `useFrame`. Do not subscribe components to values that change 60×/s.
- Slow state (menu open, coins for the HUD): normal React state or zustand selectors.

Helpers (input, cameras, loading screen, instancing, shadows, labels): `drei-game-helpers`.

## Hooks that matter

- `useThree()` → `{ camera, scene, gl, size, invalidate, viewport }`.
- `useLoader(Loader, url)` caches by URL; drei `useGLTF(url)` adds Draco/Meshopt support. Call `useGLTF.preload(url)` at module level.
- `gltfjsx` (`npx gltfjsx model.glb --transform`) turns a model into a typed JSX component and also compresses it.

## Performance rules (from the R3F docs)

- Each mesh is a draw call. Aim for a few hundred; ~1000 is the ceiling.
- Share geometries and materials (`useMemo` or module scope) instead of one per object.
- Many copies of the same thing → `<instancedMesh>` or drei `<Instances>`/`<Merged>`.
- Don't mount/unmount during play; toggle `visible`. Mounting recompiles materials.
- Level of detail: drei `<Detailed distances={[0, 20, 50]}>` with high/mid/low meshes.
- Nested `<Suspense>`: show a low-res model as fallback while the full one loads.
- `PerformanceMonitor` (drei): `onDecline={() => setDpr(1)}` / `onIncline={() => setDpr(2)}`; `onFallback` for a lowest baseline.
- Movement regression: call `state.performance.regress()` while the camera moves; read `performance.current` to skip heavy effects.
- `frameloop="demand"` only for non-game scenes (menus, viewers); call `invalidate()` after mutations. Games normally keep the default `always`.
- Use `startTransition` for expensive React state changes so frames don't drop.
- Colour: create colours/materials inside the Canvas, or make sure `THREE.ColorManagement.enabled = true` if created at module scope.

## Gotchas

- `dispose={null}` on reused GLTF groups stops R3F disposing shared geometry when one copy unmounts.
- `<primitive object={scene} />` can only be mounted once; clone (`scene.clone()` or drei `<Clone>`) for copies.
- Pointer events raycast every mesh under the cursor; on big maps add three-mesh-bvh or set `raycast={() => null}` on decoration.
