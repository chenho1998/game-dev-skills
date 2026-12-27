---
name: drei-game-helpers
description: The parts of drei (@react-three/drei 10, for React Three Fiber 9) that matter in a game - keyboard input, cameras, model and animation loading, loading screen, shader warm-up, instancing, LOD, shadows, lighting, adaptive quality and HUD labels. Use when writing an R3F game and reaching for a helper instead of hand-rolling three.js code.
---

# drei for games

drei is the pmndrs helper library for React Three Fiber (MIT). Version 10.x needs `@react-three/fiber` ^9, React 19 and three >= 0.159 (checked Dec 2026: 10.7.9). Most components have moved docs to pmndrs.github.io/drei; the names below are stable.

Use it with `react-three-fiber` (loop and state rules) and `web-3d-game-stack` (versions, pipeline).

## Input: `KeyboardControls`

```jsx
const map = useMemo(() => [
  { name: 'forward', keys: ['ArrowUp', 'KeyW'] },
  { name: 'back',    keys: ['ArrowDown', 'KeyS'] },
  { name: 'left',    keys: ['ArrowLeft', 'KeyA'] },
  { name: 'right',   keys: ['ArrowRight', 'KeyD'] },
  { name: 'jump',    keys: ['Space'] },
], [])
<KeyboardControls map={map}><Canvas>…</Canvas></KeyboardControls>

// in the player: read it non-reactively inside the loop
const [sub, get] = useKeyboardControls()
useFrame((_, dt) => { const { forward, jump } = get(); /* move by dt */ })
// one-shot actions (jump, fire) via subscribe, not polling
useEffect(() => sub(s => s.jump, pressed => pressed && tryJump()), [])
```
- Never use the reactive form (`useKeyboardControls(s => s.forward)`) for movement: it re-renders on every key change.
- Use `event.code` names (`KeyW`) so WASD works on AZERTY/other layouts. Add touch buttons that write the same action names for mobile.
- It's DOM only. Gamepads need your own `navigator.getGamepads()` poll in `useFrame`.

## Cameras and controls

- **Follow camera for a character:** write it yourself in `useFrame` (lerp position toward an offset behind the player with `1 - Math.exp(-k*dt)`, `lookAt` a point slightly ahead). Orbit-style controls fight the player for the camera.
- **`CameraControls`** (camera-controls v3 since drei 10.5): menus, level editors, photo mode, cutscene moves (`setLookAt(..., true)` animates). `makeDefault` so other drei pieces find it.
- **`PointerLockControls`**: first-person mouse look; needs a click to lock (browser rule), show a "click to play" overlay.
- **`PerspectiveCamera makeDefault`** / `OrthographicCamera makeDefault` to swap cameras per game mode.

## Loading models and animation

- `useGLTF(url)` returns `{ scene, nodes, materials, animations }`. Draco and Meshopt are on by default. Call `useGLTF.preload(url)` at module level for the next level.
- `npx gltfjsx model.glb --transform` makes a typed component and a compressed copy; edit the component, not the GLB.
- `useAnimations(animations, ref)` gives `actions`; crossfade with `actions.run.reset().fadeIn(0.2).play(); actions.idle.fadeOut(0.2)`. Keep one mixer per character.
- Copies: `<Clone object={scene} />` (or `SkeletonUtils.clone` for skinned meshes). A `<primitive object={scene}>` can mount once only.
- `useKTX2` for GPU-compressed textures (pairs with glTF Transform's KTX2 output).

## Loading screen and first-frame hitches

- `useProgress()` → `{ progress, active, errors }`; render it in normal DOM outside the Canvas, so the overlay shows before WebGL is ready. Select only what you need (`useProgress(s => s.progress)`).
- `<Preload all />` compiles every material once at load. Without it, shaders compile the first time an object enters view, which is the classic "stutter when the first enemy appears".

## Many objects

- `<Instances limit={n}>` + `<Instance>`: one draw call for hundreds of copies (coins, trees, crates). Each `<Instance>` takes position, rotation, scale, color and pointer events. `createInstances()` when two instanced sets nest.
- `<Merged meshes={…}>`: several different small meshes that always appear together.
- For physics on instances use Rapier's `InstancedRigidBodies` instead (see `rapier-physics`).
- `<Detailed distances={[0, 25, 60]}>` with high/mid/low children = LOD.
- `<Bvh firstHitOnly>` around a big static level speeds up pointer raycasts (see `three-mesh-bvh`).

## Light, shadows and sky

- `<Environment files="/hdri/level.hdr" />` (self-host the file; the `preset` prop pulls from a CDN and is not for production). `environmentIntensity` to balance with direct lights.
- `<Sky sunPosition={…} />` for a cheap procedural daytime sky.
- `<ContactShadows frames={1} />` for soft ground shadows under static props; leave frames unset only for moving objects (it re-renders the scene each frame).
- `<BakeShadows />` freezes all shadow maps once mounted: perfect for static levels, wrong for moving characters (use a separate small shadow-casting light for them).
- `<AccumulativeShadows>` looks great but is for still or slow scenes, not gameplay.

## Quality scaling

- `<PerformanceMonitor onDecline={() => setDpr(1)} onIncline={() => setDpr(2)} onFallback={…}>` around the scene; also switch off heavy effects in `onDecline`.
- `<AdaptiveDpr pixelated />` and `<AdaptiveEvents />` lower resolution/raycasting while the canvas regresses (movement).

## HUD and labels

- Screen-space HUD (score, timer, menus): plain React DOM over the canvas, not drei. Cheaper and accessible.
- In-world labels (name tags, "Press E"): `<Html center distanceFactor={10} occlude>`; each one is a DOM node, so keep it to a handful on screen.
- 3D text: `<Text>` (SDF, sharp at any size). Always-facing sprites/health bars: `<Billboard>`.
- Quick effects: `<Trail>` behind a moving object, `<Sparkles>` for ambient magic dust, `<Outlines>` for selection highlight. For real particle effects use `three-quarks-vfx`.

## Gotchas

- `Html` and `KeyboardControls` are web-only (not in the React Native build).
- Many drei helpers suspend; keep them inside `<Suspense>` or the whole canvas blanks while loading.
- Don't mount/unmount drei shadow or environment components during play (recompiles shaders); toggle props instead.
