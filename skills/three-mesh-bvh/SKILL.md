---
name: three-mesh-bvh
description: Fast raycasting and spatial queries on large three.js meshes with three-mesh-bvh 0.10. Use when raycasts, mouse picking, ground snapping, line-of-sight or custom collision on a big map are slow.
---

# three-mesh-bvh for games

A BVH (bounding volume hierarchy) lets a raycast skip almost all triangles. Example from the project: 500 rays against an 80,000-triangle model at 60 fps. Plain three.js raycasting tests every triangle.

## When to use it vs Rapier

- Rapier already has its own acceleration for physics and its own `world.castRay` / shape casts against colliders. Use those when the question is about physics colliders.
- Use three-mesh-bvh when you raycast against **render meshes**: mouse picking on a detailed level, decals, foot IK on terrain, camera collision with visual geometry, line of sight against complex buildings, or a lightweight custom character controller without a physics engine.

## Setup (once, at app start)

```js
import * as THREE from 'three'
import { computeBoundsTree, disposeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh'
THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree
THREE.BufferGeometry.prototype.disposeBoundsTree = disposeBoundsTree
THREE.Mesh.prototype.raycast = acceleratedRaycast

levelGeometry.computeBoundsTree()       // once per static geometry
raycaster.firstHitOnly = true           // big speed-up when you only need the nearest hit
```
In R3F, drei's `<Bvh firstHitOnly>` wrapper does the same for everything inside it.

## Direct queries (local space!)

```js
const inv = new THREE.Matrix4().copy(mesh.matrixWorld).invert()
ray.applyMatrix4(inv)                     // move query into the mesh's local space
const hit = geometry.boundsTree.raycastFirst(ray)
hit?.point.applyMatrix4(mesh.matrixWorld) // back to world space
sphere.applyMatrix4(inv); geometry.boundsTree.intersectsSphere(sphere)
```
`shapecast` is the general tool for capsule/sphere vs world collision (see the official "Player movement" and "Sphere physics" examples).

## Big maps and loading

- Build the BVH off the main thread: `import { GenerateMeshBVHWorker } from 'three-mesh-bvh/worker'` → `worker.generate(geom).then(bvh => geom.boundsTree = bvh)`. `ParallelMeshBVHWorker` uses SharedArrayBuffer when available.
- Pre-bake: `MeshBVH.serialize(bvh)` at build time, `MeshBVH.deserialize(data, geometry)` at load — no build cost on the player's machine.
- `BatchedMesh` supported via `computeBatchedBoundsTree`; `ObjectBVH` (new, API may change) accelerates scene-wide raycasts and frustum culling across many objects.

## Gotchas

- The tree is static. Skinned or morphing meshes need `SkinnedMeshBVH`, or call `refit()` after moving vertices yourself.
- Building adds an index buffer to non-indexed geometry unless `indirect: true`.
- Many geometry groups = one root per group = slower; merge materials where possible.
- Centre huge, far-off-origin geometry (`geometry.center()`) before building to avoid float precision errors.
- `InterleavedBufferAttribute` index buffers are not supported.
