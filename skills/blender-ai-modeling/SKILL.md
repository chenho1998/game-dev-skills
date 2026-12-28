---
name: blender-ai-modeling
description: Have an AI agent build 3D models and scenes in Blender from code, reliably: measured reference, every size in parts.json, three build passes (grey, bevel, final), render-and-look after each pass, a script that catches floating parts, then a game-ready GLB. Includes tested build.py and gap_check.py (Blender 5 via the bpy Python package, no Blender window). Use when an agent makes props, vehicles, buildings or scenes for a game, or when AI-made models come out as grey boxes, wrong sizes or parts floating in the air.
---

# AI modeling in Blender, from code

An agent asked for "a nice 3D model" has to guess every size, has nothing to compare against, and can't see its mistakes. Give it measurements, a picture and a way to test its own output, and it can build props, vehicles and whole streets.

## Two ways to connect

| | Live (MCP) | Headless (bpy package) |
|---|---|---|
| How | Blender stays open; the agent sends it Python through an add-on | The agent writes Python files and runs them with `import bpy`; no Blender window |
| Good for | learning, fixing an existing .blend, small models, watching it build | long builds, many variants, overnight renders, version control, CI |
| Setup | Official Blender Lab connector: Claude Desktop → Connectors → Blender; in Blender Preferences → System turn on Allow Online Access, install the add-on from blender.org/lab/mcp-server, check the server is running and code execution is on. For Claude Code: `claude mcp add --scope project --transport stdio blender -- uv run --directory <blender_mcp clone>/mcp blender-mcp` | `uv venv --python 3.13 && uv pip install bpy==<blender version>` (bpy needs the exact Python version its release was built for: 3.11 for bpy 4.x/5.0, 3.13 for 5.3) |
| Limits | Live requests time out after ~300 s; the official and community add-ons (`blender-mcp`, see `blender-for-games`) both use port 9876, so run only one; the browser version of Claude can't reach a desktop Blender | no live view: the agent must render and look |

The headless way keeps the model as text files, so you can rebuild from zero, change one number, or go back to yesterday's version with git.

## Which model does what

Use the strongest model where an early error multiplies: measuring the reference, laying out parts.json, tricky geometry, reviewing renders. Hand settled, repetitive work to a cheaper model: carrying out an approved plan, variants, renaming, exporting, batch rendering. Two failures on the same part by the cheap model means the strong one takes that part. In Claude Code, `/model opusplan` plans with Opus and builds with Sonnet.

## Project rules (put in CLAUDE.md / AGENTS.md)

```markdown
# Modeling rules
- Python: .venv/bin/python with the bpy package. Write each version to a new .blend; my files are read-only.
- Sizes and positions live only in parts.json, in cm. Code reads them; it never hard-codes a number.
- Axes: +X right, -Y towards the viewer, +Z up; the floor is Z = 0.
- Each part names what supports it in "on" (null = stands on the floor).
- Build order: grey → bevel → final. Each step waits for my OK.
- Every edit ends with: gap_check.py, a render, and you looking at that render.
- Tell me three numbers/things: gaps found, triangles, the biggest visible flaw.
- One change per fix, then render again.
- For the game: respect the triangle budget, export GLB (web) or FBX (Unity), share one atlas material where you can.
```
Ask for **the worst problem**, never "does it look good?" (that always gets a yes).

## The workflow

**1. Measurable reference.** One real size (total width is enough), a straight front view (plus side view if depth matters), and a list of parts you can name. A part you can't name, the agent will guess.
> Attached: front photo, overall width 46 cm. Don't model anything yet. Name each part you can see, give each a size in cm worked out from that width, and flag the sizes you're guessing. Ask me up to five questions about the guesses.

**2. Numbers before geometry.** Write `parts.json` (see `example/parts.json`): `shape`, `size` [x,y,z] cm, `at` (centre), `on` (its support, `null` for parts on the floor), `color`, optional `bevel` and `rot`. A wider handle is then one number, and the code never changes.
> Turn the agreed list into parts.json. Before any Blender code, stack the heights in a short table so I can see the skids touch the floor and the handle touches its brackets.

**3. Three passes, one per prompt, render after each.**
- **Grey:** primitives only, one neutral material. Review nothing but proportions: fixing them here is a number in parts.json, fixing them after texturing is rework.
- **Bevel:** the same shapes with softened edges, which pick up highlights and stop the model looking like a blockout. Triangle count jumps (the example goes 356 → 2,708), so watch the game budget.
- **Final:** a material per colour (base colour, roughness, metallic) and a simple three-light setup: big soft key, dim cool fill, rim light from behind. Have the agent name the worst-looking thing (metal that looks like plastic, dark parts that lose their outline, blown-out highlights), fix only that, re-render, and cap it at three rounds.

```bash
python build.py parts.json grey  out/ --render      # look at out/grey.png
python build.py parts.json bevel out/ --render
python build.py parts.json final out/ --render --glb
python gap_check.py parts.json out/final.blend      # exit 1 if anything floats
```

**4. Let a script find the gaps.** A 1 mm gap hides in a render until the camera moves close. `gap_check.py` measures the gap between each part's world-space box and its `on` support and prints `GAP handle -> bracket_l 20.0` (mm), `FLOOR` for floor parts not at Z = 0, `SUNK` for parts more than 5 mm inside their support, then `RESULT parts=11 problems=1`; exit code 1 when anything floats. Boxes are axis-aligned, so for round or tilted parts "no gap" only means the boxes touch: look at a close render too.

## Variants (hand to the cheaper model)

> Keep parts.json as the master. Write three copies: a blue one; one 25% longer, with skids, latches and brackets moved so everything still touches; one with no handle or brackets. build.py stays as it is. Run gap_check on each copy, paste the results, and repair only a copy that reports a gap.

Great for games: colour/size variants of props, damaged versions, LOD-style simplified versions.

## Whole scenes

- **Plan before building:** an object list (which are coded, which come from a free library), a top-down map in metres, camera keyframes with times, and a list of low-resolution tests. Approve the plan before any code.
- **One script per job** (materials, layout, render, compositing), so a colour tweak never rebuilds the whole scene.
- Model objects one at a time in separate files and place them afterwards.
- Preview camera moves at thumbnail size (a few hundred pixels wide renders in seconds).
- Write one image per frame and skip frames that already exist, so a crash loses little. To fix one object, re-render just its region.
- Reuse free assets instead of modelling them: Poly Haven textures, HDRIs and models are CC0, and Blender 5.3's extensions include a lite Poly Haven library.

## From pretty model to game asset

A render-ready model is not a game-ready model. Before it goes into the game:
- **Triangle budget** per asset (mobile prop: hundreds to low thousands; hero vehicle: 10–30k). Bevel only edges the player sees; use fewer bevel segments or bake detail into a normal map. A 7-million-triangle AI showcase car is a render, not a game asset.
- **Merge parts** that never move into one mesh, keep moving parts (wheels, doors, lids) separate with correct pivots.
- **Materials:** collapse many small materials into one palette/atlas texture (see `blender-for-games`).
- **Collision:** add simple `col_` boxes; never use the render mesh as a moving collider.
- **Export:** GLB for web (then `gltf-transform optimize`), FBX for Unity. `build.py --glb` exports; check the triangle count it prints.
- Characters: rig and check with `character-rigging-retargeting`.

## Safety

Anything the live connector sends runs as Python inside Blender with full access to your files. Keep a copy of every .blend you care about, keep unrelated private files out of the project folder, save manually before a large request (live edits aren't saved for you), and don't feed it .blend files or scripts from people you don't know.

## When it breaks

| Symptom | Check first |
|---|---|
| The agent can't reach Blender | is the add-on's server running? (the web version of Claude can't reach a desktop app) |
| It worked, then went silent | two add-ons or two Claude windows on port 9876: close one |
| Long jobs fail midway | the live link times out after about 5 minutes: break the job up or run it headless |
| Wrong scale everywhere | unit mix-up: ask for one known part's size in cm and compare |
| Black image | no lights, or the camera sits inside a mesh: print light and camera positions |
| Plastic look | every material has the same roughness, no bevels, one flat light |
| Metal renders black | metal needs something to reflect: add an HDRI or a coloured world |
| Each fix breaks another thing | requests are too big: return to the last good version and change one part at a time |

Start small: a desk object with under 25 parts and one side you can measure. `example/` holds an 11-part toolbox (`toolbox_final.png`; tested with bpy 5.3.1: 0 gaps; raising the handle 2 cm prints `GAP handle -> bracket_l 20.0` and exits 1).

Related: `blender-for-games` (game-ready checklist, export settings, community Blender MCP), `gltf-transform`, `character-rigging-retargeting`, `game-art-style`.

After the build: `blender-asset-qa` (`qa_check`: z-fighting, floating parts, normals, UVs) and `blender-game-optimization` (`mesh_stats --budget web`, `make_lods`) check and shrink the result; `blender-export-pipelines` exports and re-imports it.
