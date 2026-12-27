---
name: three-quarks-vfx
description: GPU-batched particle effects for three.js and React Three Fiber games with three.quarks (explosions, hit sparks, muzzle flash, magic, fire, smoke, trails, dust). Use when a web 3D game needs particle VFX, effect pooling, or effects designed in a visual editor and loaded from JSON.
---

# Particle VFX with three.quarks

three.quarks (MIT, Alchemist0823) is a particle engine for three.js. All systems share one `BatchedRenderer`, so many effects cost few draw calls. Checked Dec 2026: `three.quarks` 0.18.0 and `quarks.r3f` 0.18.0, both need three >= 0.182. With `postprocessing` (three < 0.188) that means **three 0.182–0.187**.

```bash
npm i three.quarks            # vanilla three.js
npm i three.quarks quarks.r3f # React Three Fiber 9
```

## The model

- **One `BatchedRenderer` per scene**, added to the scene and updated every frame with `delta`. Forget the update and nothing moves.
- A **`ParticleSystem`** = emitter shape + start values + behaviours + material + render mode. `scene.add(system.emitter)` then `batchRenderer.addSystem(system)`.
- Values: `ConstantValue(5)`, `IntervalValue(1, 2)` (random in range), `PiecewiseBezier` curves for over-life changes. Colours are quarks' `Vector4` (r, g, b, a), imported from `three.quarks`.
- **Shapes:** Point, Sphere, Hemisphere, Cone, Circle, Grid, Mesh surface (emit from a model, e.g. a burning car).
- **Render modes:** `BillBoard` (camera-facing sprites: smoke, sparks), `StretchedBillBoard` (velocity-aligned: bullets, rain, speed lines), `Mesh` (3D debris, shell casings), `Trail` (ribbons: sword swings, comets).
- **Behaviours:** ColorOverLife, SizeOverLife, RotationOverLife, force fields, orbital motion, texture-sheet animation, sub-emitters (spark spawns smoke).

## Minimal burst (hit spark)

```js
import { BatchedRenderer, ParticleSystem, ConstantValue, IntervalValue, ConstantColor,
         SphereEmitter, RenderMode, SizeOverLife, PiecewiseBezier, Bezier, Vector4 } from 'three.quarks'

const batch = new BatchedRenderer(); scene.add(batch)

const spark = new ParticleSystem({
  duration: 0.3, looping: false,
  startLife: new IntervalValue(0.15, 0.35),
  startSpeed: new IntervalValue(4, 9),
  startSize: new IntervalValue(0.05, 0.12),
  startColor: new ConstantColor(new Vector4(1, 0.8, 0.3, 1)), // quarks' own Vector4, not THREE's
  emissionOverTime: new ConstantValue(0),
  emissionBursts: [{ time: 0, count: new ConstantValue(25), cycle: 1, interval: 0.01, probability: 1 }],
  shape: new SphereEmitter({ radius: 0.05 }),
  material: new THREE.MeshBasicMaterial({ map: sparkTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }),
  renderMode: RenderMode.StretchedBillBoard, speedFactor: 0.05,
  behaviors: [ new SizeOverLife(new PiecewiseBezier([[new Bezier(1, 0.6, 0.2, 0), 0]])) ],
})
scene.add(spark.emitter); batch.addSystem(spark)
// per frame: batch.update(delta)
```
This snippet type-checks against three.quarks 0.18.0 + three 0.187 and runs (25-spark burst, verified 27 Dec 2026). The README still shows a `maxParticle` option and `THREE.Vector4` colours: both fail in 0.18. The API moves between 0.x releases, so check the installed `.d.ts` files after an upgrade.

## Designing effects

- Build looks in the visual editor (quarks.art/create), export JSON, load at runtime:
```js
new QuarksLoader().load('/vfx/explosion.json', fx => { QuarksUtil.addToBatchRenderer(fx, batch); scene.add(fx) })
```
- It can import Unity Shuriken particle systems, so effects made for Tapau Run's Unity side can be ported to a web version.

## Game rules

- **Pool, don't create.** Load each effect once, then per hit: `const fx = template.clone(); scene.add(fx); QuarksUtil.addToBatchRenderer(fx, batch); QuarksUtil.setAutoDestroy(fx, true); QuarksUtil.play(fx)`. For very frequent effects (bullets) keep a fixed pool of N clones and restart the oldest instead of cloning.
- **Budget:** keep burst counts and emission rates low per system; a few thousand live particles total is plenty for a web game. Overdraw (big transparent sprites stacked on screen) costs more than particle count; keep smoke sprites small or few on mobile.
- **Additive + `depthWrite: false`** for fire, sparks, magic; normal blending for smoke and dust. Transparent sorting is per batch, so mixing many blend types costs batches.
- **Bloom:** emissive-looking particles pair with selective bloom (`postprocessing` skill). Push colour values above 1 or use emissive strength so only VFX glow.
- **Time:** drive `batch.update` with the same clamped game delta as everything else; pause the game = stop updating. For trailers or deterministic captures, step it with a fixed delta per frame (see `agent-3d-studio`).
- **Soft particles** (no hard line where smoke meets the floor): WebGL needs a depth pre-pass and `setDepthTexture`; WebGPU reads depth by itself.

## React Three Fiber

```jsx
import { QuarksProvider, ParticleSystem } from 'quarks.r3f'
<Canvas><QuarksProvider><ParticleSystem duration={5} looping startLife={[1, 2]} startSpeed={[2, 4]}
  startSize={0.5} emissionOverTime={40} shape={coneShape} renderMode={RenderMode.BillBoard}
  behaviors={behaviors} autoPlay /></QuarksProvider></Canvas>
```
`useMemo` the shape and behaviour objects, or they rebuild every render. Editor JSON effects: `<QuarksEffect>` or `useQuarksEffect(url)` from `quarks.r3f`.

## WebGPU

`three.quarks/webgpu` has its own `BatchedRenderer` for three's `WebGPURenderer` (also runs on its WebGL2 fallback); `await renderer.init()` before the first frame. Targets: `desktop` (same look as WebGL), `mobile` (tile-GPU tuned, soft particles off), `auto`. Semi-transparent overlaps blend slightly lighter than WebGL unless you render through `QuarksCompositor` (costs two full-screen passes). Stay on WebGL unless the game already uses WebGPU.
