---
name: blender-uv-pbr-baking
description: UVs, PBR materials and texture baking for game assets in Blender - unwrap strategy, texel density that matches across props, materials that export to glTF and Unity, and headless bakes of normal, AO and roughness maps from a high-poly to a low-poly mesh with an ORM pack. Use when a model needs textures, or detail moved from a dense mesh into maps.
---

# UVs, materials and baking for games

## UVs

- **Props:** Smart UV Project (angle ~66°, margin 0.01–0.02), then check islands aren't tiny. **Characters and anything that deforms:** mark seams by hand along hidden lines (inside arms, under the chin, along the back), unwrap, then straighten big islands.
- **Margin (padding):** at least 4–8 px at the final texture size, or mipmaps bleed neighbouring islands into each other at a distance.
- **One UV map for colour, a second only if needed** (lightmaps in Unity can generate their own).
- **Texel density:** pick one number per game and keep props consistent, so a crate next to a barrel isn't twice as blurry.

```bash
python texel_density.py -- --blend props.blend --texture 1024 --target 512 --tol 25
```
Prints pixels per metre and UV coverage per object; exit 1 if any object is outside the target band. Rough targets: ~256 px/m for small mobile props seen from afar, ~512 px/m for third-person web games, ~1024 px/m for close-up desktop props. Tested: a 1 m cube with Smart UV at 1024² measured 333 px/m and 64% coverage, flagged against a 512 target.

## Materials that survive export

- Use one **Principled BSDF** per material, fed only by image textures, the UV map and a Normal Map node. Procedural nodes (noise, wave, color ramps) don't export: bake them first.
- Packing for glTF: base colour (sRGB) separate; **occlusion in R, roughness in G, metallic in B** of one Non-Color texture (`--pack-orm` below writes exactly that). Unity's Standard/URP Lit wants metallic in R and smoothness (1 − roughness) in alpha instead: convert in the engine import or a small script, don't assume one texture fits both.
- Normal maps: tangent space, OpenGL / +Y green (glTF and Unity both use this). A DirectX-style map looks lit from below.
- Emission strength above 1 exports to glTF with `KHR_materials_emissive_strength` and pairs with bloom (`postprocessing`).
- Fewer materials = fewer draw calls: atlas small props onto one texture, or use trim sheets for buildings.

## Baking: `bake_maps.py`

```bash
# detail from a high-poly sculpt or bevelled model onto the low-poly game mesh
python bake_maps.py -- --blend crate.blend --low Crate_low --high Crate_high --maps normal ao roughness --size 1024 --out textures/ --pack-orm
# AO only, from the mesh itself
python bake_maps.py -- --blend rock.blend --low Rock --maps ao --size 512 --out textures/
```
- The low mesh needs UVs (the script stops and says so). Put the high mesh in the same place as the low one.
- `--extrusion` (default 0.02 m) is how far bake rays start outside the low mesh. Holes or garbage in the normal map → raise it; details from neighbouring parts leaking in → lower it, or bake parts separately ("exploded" bake).
- Writes `<low>_<map>.png` and with `--pack-orm` `<low>_orm.png`. Prints each map's average colour: a normal map averaging about (0.5, 0.5, 1.0) everywhere means the high mesh added no detail (wrong object, or it isn't overlapping).
- Cycles on the CPU is fine: a 256² normal+AO+roughness bake took about a second in testing, 1024² with 32 samples takes seconds to a minute.

Tested 28 Dec 2026: a bevelled, subdivided cube baked onto a plain cube gave a normal map with the bevels visible as coloured edges on flat blue, plus AO, roughness and an ORM pack.

## After baking

1. Plug the maps into the low mesh's material (base colour → Base Color, ORM → separate R/G/B to AO/Roughness/Metallic, normal → Normal Map node set to Non-Color).
2. Delete or hide the high mesh before export.
3. Run `asset_qa.py` and `export_check.py`; then compress textures for the target (`gltf-transform` KTX2/WebP for web, Unity's ASTC/ETC for mobile).

Related: `blender-game-qa`, `blender-export-check`, `gltf-transform`, `game-art-style` (style sheet before texturing).
