---
name: blender-game-qa
description: Check a Blender model is fit for a game before export - triangle, material and texture cost against a mobile, web or desktop budget, mesh health (holes, flipped faces, z-fighting, missing UVs, bad skin weights), four preview renders to look at, and decimated LODs. Use after modelling or AI generation and before exporting a prop, vehicle or character.
---

# Game asset QA in Blender

Three scripts, all headless (see `blender-headless` for setup). Run them in this order: health first (a broken mesh makes every other number wrong), then cost, then LODs if the cost is too high.

## 1. Mesh health: `asset_qa.py`

```bash
python asset_qa.py -- --blend crate.blend [--objects Crate] [--max-influences 4] [--allow-open] [--shots qa/]
```
Errors (exit 1): open edges (holes; use `--allow-open` for planes, cards and decals), edges shared by three or more faces, faces wound against their neighbours (the black patches you see in engines), faces lying on top of other faces in the same or another object (z-fighting), no UV map, skinned vertices no bone moves, vertices with more bone influences than the target allows (4 for most mobile and web pipelines).
Warnings: degenerate faces, loose vertices/edges, UV faces collapsed to nothing, UVs outside 0..1 (fine for tiling textures, wrong for an atlas), weights that don't add up to 1, empty or missing image textures. Info: face count and number of separate pieces per object.
`--shots` renders front, side, back and three-quarter views (480×360, Cycles CPU, a few seconds each). Look at them: scripts find broken geometry, eyes find ugly geometry.

Tested 28 Dec 2026: a clean bevelled crate passed; a test file with a missing face, a flipped face, two overlapping floor planes, a mesh with no UVs and a skinned cube with one unweighted vertex reported each of those.

## 2. Cost and budget: `asset_stats.py`

```bash
python asset_stats.py -- --blend scooter.blend --budget mobile --kind prop
python asset_stats.py -- --import exports/hero.glb --budget web --kind character
```
Counts evaluated triangles (what the engine gets), materials, an estimated draw-call count (one per mesh per material it uses), unique textures and their memory uncompressed with mipmaps (a 2048² RGBA texture is about 21 MB before GPU compression), and deform bones. LOD copies (`_LOD1`, `_LOD2`…) and collision meshes (`UCX_`, `col_`, `-col`, `-colonly`) are listed but not added to the render total.

Budget presets in the script are starting points written for this repo; change them per game:

| Preset | Prop triangles | Character triangles | Materials | Largest texture |
|---|---|---|---|---|
| mobile (Tapau Run on phones) | 2,000 | 10,000 | 2 | 1024 |
| web (three.js / R3F games) | 6,000 | 25,000 | 3 | 2048 |
| desktop | 25,000 | 70,000 | 5 | 4096 |

What actually costs frames is usually not one asset's triangle count but how many are on screen, how many materials (draw calls) and how much transparent overdraw. A 2,000-triangle tree repeated 300 times is 600,000 triangles unless it's instanced and LOD'd.

## 3. LODs: `make_lods.py`

```bash
python make_lods.py -- --blend rock.blend --objects Rock --ratios 0.5 0.25 0.1 --out rock_lods.blend
python make_lods.py -- --blend panel.blend --objects Panel --mode planar --angle 5 --out panel_lods.blend
```
Makes `<name>_LOD1…` copies from the evaluated mesh. `collapse` (ratio of triangles to keep) suits organic shapes and scans; `planar` dissolves flat areas (angle limit grows per level) and suits hard-surface props made of flat panels. Tested: a 3,968-triangle sphere gave 1,984 / 992 / 396; a subdivided 972-triangle panel cube planar-dissolved to 12.

Copies are static snapshots: for skinned characters build LODs on a copy that keeps the armature modifier and vertex groups, then run `asset_qa.py` on each level (weights survive decimation badly at low ratios). Engines: Unity's LOD Group takes `_LOD0/1/2` children; three.js/R3F uses drei `<Detailed>`; glTF has no LOD standard, so export levels as separate nodes or files.

## Fixing what the checks find

| Finding | Usual fix |
|---|---|
| open edges | fill the hole (F), or delete the hidden face only if the player can never see inside |
| flipped faces | Mesh → Normals → Recalculate Outside; then check mirrored parts were applied |
| z-fight | delete one of the two faces, or move a decal 1–2 mm off the surface |
| no UV | Smart UV Project for props, then repack; real unwraps for characters |
| unweighted / too many bones | weight paint, then Weights → Limit Total (4) and Normalize All |
| over the triangle budget | dissolve flat edge loops first, then decimate, then bake detail into a normal map (`blender-uv-pbr-baking`) |
| too many materials | merge into one material with a texture atlas or trim sheet |

Related: `blender-headless`, `blender-export-check` (prove the exported file matches), `blender-for-games`, `performance-optimization` (frame budget in the engine).
