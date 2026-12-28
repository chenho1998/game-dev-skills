---
name: blender-ai-modeling
description: Have an AI agent build 3D models and scenes in Blender from code, reliably: measured reference, every size in parts.json, three build passes (grey, bevel, final), render-and-look after each pass, a script that catches floating parts, then a game-ready GLB. Includes tested build.py and gap_check.py (Blender 5 via the bpy Python package, no Blender window). Use when an agent makes props, vehicles, buildings or scenes for a game, or when AI-made models come out as grey boxes, wrong sizes or parts floating in the air.
---

# AI modeling in Blender, from code

Most "make a cool 3D model" results fail for three reasons: no sizes, no reference, and no way for the agent to check its own work. Fix those three and the agent can build props, vehicles and whole streets.

## Two ways to connect

| | Live (MCP) | Headless (bpy package) |
|---|---|---|
| How | Blender stays open; the agent sends it Python through an add-on | The agent writes Python files and runs them with `import bpy`; no Blender window |
| Good for | learning, fixing an existing .blend, small models, watching it build | long builds, many variants, overnight renders, version control, CI |
| Setup | Official Blender Lab connector: Claude Desktop → Connectors → Blender; in Blender Preferences → System turn on Allow Online Access, install the add-on from blender.org/lab/mcp-server, check the server is running and code execution is on. For Claude Code: `claude mcp add --scope project --transport stdio blender -- uv run --directory <blender_mcp clone>/mcp blender-mcp` | `uv venv --python 3.13 && uv pip install bpy==<blender version>` (bpy needs the exact Python version its release was built for: 3.11 for bpy 4.x/5.0, 3.13 for 5.3) |
| Limits | Live requests time out after ~300 s; the official and community add-ons (`blender-mcp`, see `blender-for-games`) both use port 9876, so run only one; the browser version of Claude can't reach a desktop Blender | no live view: the agent must render and look |

The headless way keeps the model as text files, so you can rebuild from zero, change one number, or go back to yesterday's version with git.

## Which model does what

Give the strongest model the work where a mistake spreads: reading the reference, writing parts.json, building hard geometry, judging renders. Give a cheaper, faster model the work that is already decided: running an approved plan, colour and size variants, renames, exports, batch renders. If a cheaper model gets the same part wrong twice, switch that part to the strong one. In Claude Code, `/model opusplan` plans with Opus and builds with Sonnet.

## Project rules (put in CLAUDE.md / AGENTS.md)

```markdown
# 3D asset rules
- Blender through bpy, run with .venv/bin/python. Never overwrite a .blend I made; save new versions.
- parts.json holds every size and position in centimetres. Never type a size into code.
- X is width, Y is depth (front is negative), Z is up. Ground is Z = 0.
- Every part has a name and an "on" field: the part it rests on.
- Work in stages: grey, bevel, final. Don't start the next stage until I approve.
- After every change: run gap_check.py, render, open the PNG and look at it.
- Report: number of gaps, triangle count, and the worst problem you can see.
- If something looks wrong, change one thing and render again.
- Game assets: stay under the triangle budget, export GLB/FBX, one material per atlas where possible.
```
Ask for **the worst problem**, never "does it look good?" (that always gets a yes).

## The workflow

**1. Measurable reference.** One real size (total width is enough), a straight front view (plus side view if depth matters), and a list of parts you can name. A part you can't name, the agent will guess.
> Here is the front view. Real width is 44 cm. No Blender code yet. 1) List every separate part. 2) Estimate each size in cm from the known width. 3) Mark the numbers you're unsure about and ask me about them, at most five questions.

**2. Numbers before geometry.** Write `parts.json` (see `example/parts.json`): `shape`, `size` [x,y,z] cm, `at` (centre), `on` (the part it touches, `null` for parts on the ground), `color`, optional `bevel` and `rot`. A wider handle is then one number, and the code never changes.
> Write parts.json from the list we agreed. Then add up the heights and show the math: do the feet reach Z = 0, does the handle rest on its posts? No Blender code yet.

**3. Three passes, one per prompt, render after each.**
- **Grey:** plain boxes and cylinders, one grey material. Judge proportions only; a wrong proportion now costs one number, later it costs a redo.
- **Bevel:** same shapes, rounded edges (real objects have no perfectly sharp edges; bevels catch light and make it look manufactured). Triangle count jumps (the example goes 332 → 2,332), so watch the game budget.
- **Final:** materials (each is just colour, roughness, metallic) and light: one large soft key from upper left, a weak cool fill from the right, a rim from behind. Check: does metal read as metal, do black parts keep their shape, is anything overexposed? Fix the worst, render again, stop after three rounds.

```bash
python build.py parts.json grey  out/ --render      # look at out/grey.png
python build.py parts.json bevel out/ --render
python build.py parts.json final out/ --render --glb
python gap_check.py parts.json out/final.blend      # exit 1 if anything floats
```

**4. Let a script find the gaps.** A 1 mm gap hides in a render until the camera moves close. `gap_check.py` compares each part's bounding box with its `on` part and prints `GAP handle -> post_l 20.0 mm`, plus parts not on the ground and parts sunk >5 mm into their support. Bounding boxes are rectangles, so for curved or tilted parts "0 gaps" means "probably touching": look closely.

## Variants (hand to the cheaper model)

> parts.json is approved. Make three variants: 1) same shape, body cream; 2) body 20% wider, move feet, posts and handle so nothing floats; 3) no handle, no posts. Save each as its own parts file. Don't touch build.py. Run gap_check on all three and show the output. Fix only the variant with a non-zero gap.

Great for games: colour/size variants of props, damaged versions, LOD-style simplified versions.

## Whole scenes

- **Plan first:** list objects (build in code, or take from Poly Haven / an asset library), a top view with positions in metres, the camera path as points with times, what to test at low resolution. Wait for approval.
- **Split code by job:** textures, scene layout, render, final picture. A colour change shouldn't rebuild the street.
- Build each object alone in its own file, then place it.
- Test camera moves at tiny resolution first (~384 px wide is seconds per frame).
- Render each frame to its own file and skip finished ones, so a crash costs one frame. Re-render only a cropped region to fix one object.
- Don't model what exists for free: Poly Haven (CC0) textures, HDRIs and props; Blender 5.3 ships a lite Poly Haven library in its extensions.

## From pretty model to game asset

A render-ready model is not a game-ready model. Before it goes into the game:
- **Triangle budget** per asset (mobile prop: hundreds to low thousands; hero vehicle: 10–30k). Bevel only edges the player sees; use fewer bevel segments or bake detail into a normal map. A 7-million-triangle AI showcase car is a render, not a game asset.
- **Merge parts** that never move into one mesh, keep moving parts (wheels, doors, lids) separate with correct pivots.
- **Materials:** collapse many small materials into one palette/atlas texture (see `blender-for-games`).
- **Collision:** add simple `col_` boxes; never use the render mesh as a moving collider.
- **Export:** GLB for web (then `gltf-transform optimize`), FBX for Unity. `build.py --glb` exports; check the triangle count it prints.
- Characters: rig and check with `character-rigging-retargeting`.

## Safety

The live connector runs any Python inside Blender with nothing guarding your files. Work on a copy, keep private folders out of the project folder, save by hand before a big prompt (live changes stay unsaved until you save), and never run strangers' scripts or .blend files through it.

## When it breaks

| Symptom | Likely cause |
|---|---|
| Agent can't see Blender | add-on not running, or using the browser version of Claude |
| Worked, then stopped | a second Claude window or second add-on holds port 9876 |
| Long command dies | live timeout (~300 s): split the job or go headless |
| Everything huge or tiny | mixed units: ask for one known part's size in cm |
| Black render | no light, or camera inside an object: print both positions |
| Looks like plastic | same roughness everywhere, no bevels, one flat light |
| Metal looks black | nothing to reflect: give the world a little colour or an HDRI |
| Every fix breaks something else | prompt too big: go back to the last good version, change one part |

Start small: a desk object with under 25 parts and one side you can measure. `example/` holds a 9-part boombox (tested: 0 gaps; raising the handle 2 cm prints `GAP handle -> post_l 20.0 mm`).

Related: `blender-for-games` (game-ready checklist, export settings, community Blender MCP), `gltf-transform`, `character-rigging-retargeting`, `game-art-style`.

After the build: `blender-asset-qa` (`qa_check`: z-fighting, floating parts, normals, UVs) and `blender-game-optimization` (`mesh_stats --budget web`, `make_lods`) check and shrink the result; `blender-export-pipelines` exports and re-imports it.
