# Sources: Blender headless tools

## History

- 28 Dec 2026: Chen shared [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT, release 2.1.3). 16 of its skills were copied in unchanged (commit 7039f07).
- Same day, Chen asked for them to be rewritten as our own. The 16 copied folders and `third_party/blender-agent-skills/` were removed and replaced by five skills written from scratch: `blender-headless`, `blender-game-qa`, `blender-export-check`, `blender-uv-pbr-baking`, `blender-procedural-kits`, plus `anim_check.py` in `character-rigging-retargeting`.
- What was kept from EL4CTEO is only the idea of the toolset (headless scripts that print JSON, a budget per platform, export then re-import, kit seam checks). No text or code was taken, and none of its scripts were run here. Its folder layout (one runner, per-skill helper copies) was not used: our scripts are each one standalone file.
- The old copies remain in this repo's git history before this rewrite.

## What the new scripts are built on

Blender's Python API (`bpy`, `bmesh`, Geometry Nodes, Cycles baking, the glTF and FBX add-ons), as it behaves in Blender 5.3. Blender 5.x changes that mattered: slotted actions (no `Action.fcurves`), `mod.properties.inputs` for Geometry Nodes modifier inputs, the Random Value node's single "Value" output.

## Tests (28 Dec 2026, bpy 5.3.1 on Python 3.13, Linux, no GPU)

| Script | Test | Result |
|---|---|---|
| scene_audit.py | clean file; file with negative and unapplied scale, auto name, part below the floor, missing image | clean passed; each problem reported on the right object |
| batch.py | two files, one broken | one ok, one failed, exit 1, report written |
| asset_qa.py | clean crate; file with flipped faces, holes, no UVs, unweighted vertex, two floors in the same place | clean passed; each problem found on the right object, z-fight pair named; 4 review renders written |
| asset_stats.py | crate with a 4096² texture; LOD set | over web budget (texture), passed desktop; LOD and collision roles recognised |
| make_lods.py | sphere; flat panel | 3,968 → 1,984 / 992 / 396 tris; panel 972 → 12 (planar) |
| export_check.py | two-bone bending arm to GLB and FBX; same with Preserve Volume on | both matched; Preserve Volume flagged as 14 mm motion difference |
| bake_maps.py | bevelled high onto plain low cube, 256² | normal, AO, roughness and ORM written; normal map shows the bevels |
| texel_density.py | 1 m cube, 1024² | 333 px/m, 64% coverage, flagged vs 512 |
| scatter.py | 20 × 20 m plane; 30° slope | 111 / 94 instances for two seeds; realize → 8,096 tris; slope limit 20° → 0, 40° → 102 |
| kit_check.py | off-grid floor; matching and mismatched wall pairs | floor flagged (size, origin); matching pair 0 gaps; mismatch 2 and 4 seam points |
| anim_check.py | arm loop; broken last key; one bad key; sliding foot | pass; 684 mm loop gap; pop on frames 8–9; 300 mm foot slide |

Not tested here: the Blender app itself (can't be downloaded in this environment; the `bpy` package is the same code), Windows/macOS paths, and import into Unity or three.js.
