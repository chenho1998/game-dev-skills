---
name: blender-export-check
description: Export game assets from Blender to GLB (three.js, React Three Fiber, web) or FBX (Unity, Tapau Run) with settings that work, then re-import the file and prove it matches the source - triangles, size, materials, UVs, bones, clip length, and the skinned mesh's shape across the animation. Use before handing any model or character to a game engine.
---

# Export, then prove the file is right

A model that looks right in Blender can arrive in the engine at 100× scale, lying on its back, without its animation, or with an arm that bends wrong. The only proof is to open the exported file and compare. `export_check.py` does both in one headless run (setup: `blender-headless`).

```bash
python export_check.py -- --blend scooter.blend --objects Scooter --format fbx --out exports/scooter.fbx
python export_check.py -- --blend rider.blend --objects Body Rig --format glb --out public/models/rider.glb --samples 8 --tol-mm 2
```
It compares, object by object (matched by name, ignoring a `.001` an importer may add): triangle count, world size, number of materials, UV map present, deform bones, the active clip's length, and the bounds and centre of each skinned mesh at `--samples` whole frames spread over the clip. Exit 1 lists each difference with both values. It never changes the .blend.

Tested 28 Dec 2026 with a two-bone bending arm: GLB and FBX both matched (0 differences); with *Preserve Volume* switched on in the Armature modifier, the GLB was flagged with a 14 mm motion difference mid-clip, because glTF can't store dual-quaternion skinning. A rest-pose check would have passed it.

## Settings the script uses (and why)

**GLB for the web**
- +Y up (glTF's convention; the exporter converts from Blender's +Z).
- Modifiers applied, animations included. Then shrink with `gltf-transform` and load with drei `useGLTF`.
- One `.glb` per asset, so code can load them independently.

**FBX for Unity**
- Forward −Z, Up +Y, *Apply Scalings: FBX All*, so the root comes in at scale 1 with no 90° rotation.
- *Add Leaf Bones* off (they become junk bones in Unity's Avatar).
- *Bake Animation* on: constraints and IK become plain keys Unity can play.
- In Unity: Rig → Humanoid for people (lets clips retarget), Generic for vehicles and creatures.

## Before exporting

1. `scene_audit.py` (units, scale, names) and `asset_qa.py` (mesh health) pass.
2. Names are final: code and Unity prefabs find meshes by name.
3. Collision meshes are named as the engine expects (`UCX_` / `-col` / `col_`), or left out of the export.
4. Each clip is its own action with a clear name (`Idle`, `Run`, `Jump`). glTF exports actions as separate animations; the check compares the active one, so run it once per important clip, switching the active action in a copy if needed.

## Traps the check catches

| Difference reported | Likely cause |
|---|---|
| size ×100 or ×0.01 | scene unit scale not 1.0, or FBX scale option left at default |
| size axes swapped | object rotation not applied before export |
| tris differ | a modifier that only shows in the viewport, or n-gons triangulated differently (triangulate first if the count must be exact) |
| materials differ | empty material slots, or two slots with the same material |
| bones differ | leaf bones added, non-deform helper bones exported, or a bone excluded |
| motion differs | Preserve Volume, shape-key drivers, constraints not baked, or weights changed by the 4-influence limit |
| missing after import | object not selected for export, or hidden in a disabled collection |

Related: `blender-game-qa`, `character-rigging-retargeting` (rig checks and retargeting in engines), `gltf-transform`, `unity-mcp` (import into a live Unity editor).
