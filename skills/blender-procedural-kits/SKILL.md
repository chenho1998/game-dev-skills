---
name: blender-procedural-kits
description: Build game levels in Blender from parts instead of one big model - an editable Geometry Nodes scatter for trees, rocks and props (seed, density, slope, scale), modular wall/floor kits on a grid with a script that finds gaps and cracks at the seams, and notes on stylised (toon) looks that survive export. Use for terrain dressing, city blocks, dungeon or street kits, and any level built from repeating pieces.
---

# Procedural dressing and modular kits

## Scatter props: `scatter.py`

```bash
python scatter.py -- --blend street.blend --ground Ground --protos Palm Bin Lamp --density 0.05 --seed 7 --out street_dressed.blend
python scatter.py -- --blend hills.blend --ground Terrain --protos Tree_A Tree_B Rock --density 0.4 --max-slope 25 --scale 0.8 1.3 --out hills_v2.blend
```
Adds (or updates) a Geometry Nodes modifier named `scatter` on the ground with inputs you can still change in Blender: Density (per m²), Seed, Scale Min/Max, Max Slope, Realize. Each point picks a random prototype, a random spin around Z and a random scale; faces steeper than Max Slope get nothing. Prototypes move into a `scatter_<ground>` collection hidden from render.
- Change the look by changing the **seed**, not by hand-placing: the layout stays reproducible.
- Leave instances unrealised for glTF (turn on the exporter's GPU-instancing option, `EXT_mesh_gpu_instancing`): one mesh, many transforms, far fewer draw calls. Use `--realize` only for engines or tools that need plain meshes.
- For Unity, a scatter is usually better rebuilt in the engine (Terrain trees/details or GPU instancing) from exported prototypes; export the points as empties if exact placement matters.
- Tested 28 Dec 2026: on a 20×20 m plane, density 0.25 gave 111 instances (seed 3) and 94 (seed 4); `--realize` turned them into 8,096 triangles of real geometry; on a 30° slope, max slope 20° gave 0 and 40° gave 102.

## Modular kits: `kit_check.py`

Pieces (wall, wall-door, corner, floor, stairs) snap on a grid, usually 1, 2 or 4 m. Rules that keep them snapping:
- Size on the grid axes is a whole multiple of the grid; thickness is free.
- Origin on a grid point (usually a bottom corner), so the engine's snap works.
- Holes only on the outside faces, where the next piece covers them.
- Matching edge profiles: where two pieces meet, their border vertices line up exactly, or light leaks and shading cracks show at the seam.

```bash
python kit_check.py -- --blend kit.blend --grid 2.0
python kit_check.py -- --blend kit.blend --grid 2.0 --pair Wall_A Wall_Door x
```
Tested: a 2.3 m floor with its origin off-grid was flagged on both counts; two walls with the same edge loops matched; a wall with an extra cut showed 2 and 4 unmatched seam points.

Kit tips: model one "hero" piece, check it in-engine at player height, then derive the variants from it. Share one trim-sheet material across the kit. Name pieces by type and size (`SM_Wall_2x3_Door`).

## Stylised looks for games

Blender's toon tricks (Shader to RGB, Line Art, Freestyle) render in Blender but **don't export**. For a game:
- **Web (three.js / R3F):** `MeshToonMaterial` with a small gradient texture for bands; outlines with drei `<Outlines>` or an inverted-hull copy; flat colour palettes baked into a small texture.
- **Unity:** URP toon shaders (Shader Graph or an asset), inverted-hull outlines, ramp textures.
- In Blender, author what transfers: flat or hand-painted base colour, vertex colours, and a palette texture where each UV island samples one colour cell. Bake any painted shading into the base colour if the game has no lighting.
- Low-poly looks: flat shading needs split normals (hard edges) or the exporter averages them smooth; check with `export_check.py` that the triangle count didn't change.

Related: `blender-headless`, `blender-game-qa` (budgets with many instances), `procedural-gen` (runtime generation in the game), `game-art-style`, `three-mesh-bvh` (raycasts on big dressed levels).
