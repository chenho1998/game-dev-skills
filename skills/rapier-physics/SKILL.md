---
name: rapier-physics
description: Physics for web games with Rapier through @react-three/rapier 2 (rapier3d-compat 0.21). Use for jumping, gliding, collisions, triggers, character controllers, joints and collision layers.
---

# Rapier physics for games

Rapier is a Rust physics engine compiled to WebAssembly. `@react-three/rapier` wraps it for R3F.

## Setup

```jsx
<Canvas>
  <Suspense>                 {/* Rapier loads WASM lazily: Suspense is required */}
    <Physics gravity={[0, -9.81, 0]} debug={isDev}>
      <Level />
    </Physics>
  </Suspense>
</Canvas>
```
- Default fixed timestep 1/60 with interpolation. Keep it fixed; `timeStep="vary"` makes the sim unstable and non-deterministic.
- `debug` draws all colliders: turn on once per level to check shapes.
- `paused` prop freezes the world (pause menu).

## Body types

| Type | Use for | How to move |
|---|---|---|
| `dynamic` (default) | crates, balls, ragdolls, a physics-driven player | forces/impulses/velocity |
| `fixed` | ground, walls, level mesh | never moves |
| `kinematicPosition` | moving platforms, elevators, a controller-driven player | `setNextKinematicTranslation/Rotation` |
| `kinematicVelocity` | conveyors, spinning hazards | `setLinvel/setAngvel` |

Never set `mesh.position` on a physics body; go through the `RapierRigidBody` ref.

## Colliders

- Auto colliders from child meshes: `colliders="cuboid" | "ball" | "hull" | "trimesh" | false`.
- `trimesh` only for `fixed` bodies (level geometry). Moving bodies use primitives or `hull`.
- Prefer explicit primitives (`CuboidCollider`, `BallCollider`, `CapsuleCollider`) — fastest and most stable. A player is almost always a capsule.
- Put the centre of mass in the middle of the object or interpolation looks wrong.
- Global default: `<Physics colliders={false}>` then add colliders by hand.

## Moving things

```js
body.applyImpulse({ x: 0, y: jumpStrength, z: 0 }, true)   // one-off jump
body.addForce({ x: 0, y: 2, z: 0 }, true)                 // continuous lift (gliding)
body.setLinvel({ x: vx, y: body.linvel().y, z: vz }, true) // arcade movement, keep gravity
body.applyTorqueImpulse({ x: 0, y: 1, z: 0 }, true)
```
- Arcade feel: set velocity directly, raise `linearDamping`, use `enabledRotations={[false, true, false]}` or `lockRotations` so the player doesn't tip over.
- Gliding: clamp downward speed each frame (`if (v.y < -2) v.y = -2`) instead of fighting gravity with forces.
- Fast small objects (bullets): `ccd` on the body to stop tunnelling.
- Bouncy/slidey: `restitution`, `friction` on bodies or colliders.
- Convert Rapier vectors with `vec3()`, `quat()`, `euler()` helpers from `@react-three/rapier`.

## Character controller (Rapier built-in, move-and-slide)

```js
const cc = world.createCharacterController(0.01)  // offset gap; raise if it sticks. Don't change later.
cc.setMaxSlopeClimbAngle(45 * Math.PI / 180)
cc.setMinSlopeSlideAngle(30 * Math.PI / 180)
cc.enableAutostep(0.5, 0.2, true)                 // max step height, min step width, step on dynamic bodies
cc.enableSnapToGround(0.5)                        // stick to ground going downhill/downstairs
cc.setApplyImpulsesToDynamicBodies(true)          // push crates

// every frame:
desired.y += gravity * dt                          // gravity is YOUR job with a controller
cc.computeColliderMovement(collider, desired)
const m = cc.computedMovement()
body.setNextKinematicTranslation({ x: p.x + m.x, y: p.y + m.y, z: p.z + m.z })
grounded = cc.computedGrounded()
for (let i = 0; i < cc.numComputedCollisions(); i++) { const hit = cc.computedCollision(i) /* sfx, damage */ }
```
Use with a `kinematicPosition` body and a capsule collider. Get `world` from `useRapier()`. Remove with `world.removeCharacterController(cc)` on unmount.

## Events and triggers

- `onCollisionEnter/Exit({ target, other, manifold })`, `onContactForce` (impact strength for damage/sfx).
- Sensors: `<CuboidCollider sensor args={[5,5,1]} onIntersectionEnter={...} />` for goals, pickups, checkpoints, kill zones. Sensors produce no contacts.
- Tag bodies with `userData={{ type: 'coin' }}` and read `other.rigidBodyObject.userData` in handlers.

## Collision layers

```jsx
<CapsuleCollider collisionGroups={interactionGroups(0, [0, 1, 2])} />  // in group 0, hits 0,1,2
```
Both colliders must accept each other or nothing happens. `solverGroups` = which pairs push each other; `collisionGroups` = which pairs are detected at all. Plan layers early: player, enemies, world, pickups, projectiles.

## Other features

- Joints: `useFixedJoint`, `useSphericalJoint`, `useRevoluteJoint` (doors, wheels), `usePrismaticJoint` (sliders), `useRopeJoint`, `useSpringJoint`.
- `InstancedRigidBodies` gives each instance of an `instancedMesh` its own body (debris, coins).
- `useBeforePhysicsStep` / `useAfterPhysicsStep` for logic that must run in lockstep with physics.
- `updateLoop="independent"` lets physics run with `frameloop="demand"`.
- `world.takeSnapshot()` serialises the world (replays, rollback); restore only into an identically built world.
- Manual stepping: `const { step } = useRapier(); step(1/60)` for tests or turn-based sims.
