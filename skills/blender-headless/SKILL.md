---
name: blender-headless
description: Run Blender from scripts with no window (the bpy Python package or blender -b) for game asset work - set it up, write scripts that report JSON and fail loudly, audit a .blend before export (units, scale, origins, names, missing textures), batch-run a check over a folder, and avoid the Blender 5.x API changes that break older snippets. Start here before the other blender-* skills.
---

# Blender without a window

Every blender-* script in this repo is a plain Python file that works two ways:

```bash
# A: the bpy package (no Blender install; best for agents and CI)
uv venv --python 3.13 .venv && uv pip install --python .venv/bin/python bpy==5.3.1
.venv/bin/python scene_audit.py -- --blend level.blend

# B: a normal Blender install
blender -b --factory-startup -P scene_audit.py --python-exit-code 1 -- --blend level.blend
```
- The bpy wheel needs the exact Python its release was built for (3.13 for 5.3; 3.11 for 4.x and 5.0). A mismatch fails at `pip install`, not later.
- Arguments go after `--`. Scripts read `sys.argv` from there, so the same call works in both modes.
- `--python-exit-code 1` makes a Python error fail the run; without it Blender exits 0 and an agent thinks it worked.
- `--factory-startup` ignores the user's add-ons and preferences, so results don't depend on whose machine runs it.
- `import bpy` before `import bmesh` or `mathutils`: the bpy package only exposes those once bpy is loaded.
- Cycles renders and bakes on the CPU unless the script turns on a GPU device. That's fine for check renders at a few hundred pixels.
- Everything here was tested with bpy 5.3.1 (Python 3.13) on Linux, 28 Dec 2026.

## How the scripts behave

- They print **one JSON object** last and use exit codes: `0` passed, `1` the check found problems, `2` bad input (missing file, wrong object name). An agent should read both.
- They **never save over the input**. Anything that changes a scene writes to `--out` and refuses an `--out` that equals the input.
- They take `--objects` to limit work to named objects; without it they look at every mesh (and armature where it matters).

## Audit a scene before export: `scene_audit.py`

```bash
python scene_audit.py -- --blend scooter.blend [--objects Scooter Rider] [--max-dim 50]
```
Flags: units that aren't metric with scale 1.0, unapplied scale or rotation, negative scale (flips normals in engines), origin far from the mesh, meshes below the floor, auto-names like `Cube.001`, empty meshes, sizes under 1 mm or over `--max-dim` metres (a sign of a cm/m mix-up), and image files that aren't on disk.
Tested: a clean file passed; a file with a scaled cube, a mirrored barrel, a `Cube.001` and a missing texture reported all five.

## Run a check over a folder: `batch.py`

```bash
python batch.py ../blender-game-qa/asset_qa.py props/ --python .venv/bin/python --out qa_report.json -- --max-influences 4
python batch.py ../blender-game-qa/asset_stats.py exports/ --pattern "*.glb" --blender /path/to/blender -- --budget web
```
One fresh process per file (a crash in one file can't poison the next), the last JSON of each run collected into `--out`, exit 1 if any file failed. `.blend` files are passed as `--blend FILE`, other formats as `--import FILE` (asset_stats accepts both).

## Blender 5.x changes that break old snippets

Most code that models have seen is from Blender 4.x. On 5.x:
- Legacy action API is gone: `Action.fcurves`, `.groups`, `.id_root`. Use `obj.keyframe_insert(...)`, or the action's channelbag for its slot, and set `animation_data.action_slot` when you assign an action yourself.
- Compositor: `scene.node_tree` is now `scene.compositing_node_group`.
- Geometry Nodes modifier inputs: `mod["Socket_2"] = value` no longer works; use `mod.properties.inputs.Socket_2.value = value` (see `blender-procedural-kits/scatter.py`, which handles both).
- Random Value node: one `Value` output whatever its type, inputs named `Min`/`Max`.
- Principled BSDF inputs: `"Emission Color"`, `"Specular IOR Level"` (since 4.0).
- `Material.use_nodes` and `World.use_nodes` print a "removed in 6.0" warning; still fine in 5.x.

## Rules for agents writing new bpy scripts

1. Open the file with `bpy.ops.wm.open_mainfile`, or start empty with `read_factory_settings(use_empty=True)`; never trust whatever scene is loaded.
2. Measure from the **evaluated** object (`obj.evaluated_get(depsgraph).to_mesh()`), which is what exports; free it with `to_mesh_clear()`.
3. Work in world space when comparing objects (`obj.matrix_world @ v.co`).
4. Save copies (`save_as_mainfile(filepath=out, copy=True)`) and say where.
5. Print what was measured, not "done". A number the next step can check beats a sentence.

Related: `blender-game-qa` (budgets, mesh health, LODs), `blender-export-check` (GLB/FBX round trip), `blender-uv-pbr-baking`, `blender-procedural-kits`, `blender-for-games` (game-ready rules, Blender MCP), `blender-ai-modeling` (building models from a parts list).
