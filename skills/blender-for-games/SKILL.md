---
name: blender-for-games
description: Make game-ready models in Blender, export clean glTF (web) or FBX (Unity), and let an AI agent drive Blender through Blender MCP. Use when creating, fixing or exporting 3D assets, or setting up AI-assisted modelling.
---

# Blender for game assets (+ Blender MCP)

## Game-ready model checklist

- **Scale:** 1 Blender unit = 1 metre. Model at real size; a door is ~2 m.
- **Apply transforms** (Ctrl+A → All Transforms) before export so scale = 1, rotation = 0.
- **Origin/pivot** where the object should rotate or sit: bottom-centre for props, hinge for doors, wheel centre for wheels. Snap modular kit pieces to grid corners.
- **Polygon budget** set per object type before modelling; decimate or retopologise AI-generated meshes (they are usually far too dense).
- **Flat-shaded edges and UV seams add vertices** in the export — use them on purpose, not everywhere.
- **Low-poly palette workflow:** one small palette texture, UV islands shrunk onto colour swatches → one material for many props → very few draw calls.
- **Separate moving parts** (wheels, doors, handlebars) as their own objects with correct pivots.
- **Collision proxies:** a simple box/capsule/convex mesh next to the detailed mesh, clearly named (e.g. `col_wall_01`), hidden in game and used to build physics colliders. Never use the render mesh as a moving collider.
- **Naming:** objects, materials and actions named for how code will find them (`spawn_player`, `door_left`, `run`, `jump`). Names survive export; code looks them up.

## glTF / GLB export (for web games)

- Supported: meshes, Principled BSDF materials, unlit materials, textures, cameras, point/spot/directional lights, custom properties, keyframe/shape-key/skinned animation.
- Curves, modifiers-only geometry and non-mesh data don't survive — apply or convert to mesh (enable *Apply Modifiers*).
- **Materials** come from the Principled BSDF node only: Base Color, Metallic, Roughness, Normal map (tangent space, +Y up), Emission, Alpha. Metallic must be in the **B** channel and roughness in **G** of one texture, with colour space *Non-Color*.
- Emission strength > 1 exports via `KHR_materials_emissive_strength` → pairs with bloom (see `postprocessing`).
- **Unlit** (cheap, stylised): mix in a Light Path "Is Camera Ray" instead of Principled BSDF → `KHR_materials_unlit`.
- **Alpha:** opaque (fastest) / mask = cutout for leaves and fences (round alpha to 0 or 1) / blend only where truly needed (sorting artefacts).
- **Backface Culling** checkbox on the material → `doubleSided: false`. Leave double-sided only for thin planes.
- **Custom properties → glTF `extras`** (Include → Custom Properties). Store gameplay data here: `{"type":"coin","value":10}`, `{"collider":"box"}`; read `object.userData` in three.js.
- **Animations:** in the default *Actions* mode only actions that are active or **stashed on an NLA track** export. Stash every clip (Action Editor → Stash / Push Down). Rename the NLA track to rename the glTF animation. *NLA Tracks* mode exports each track as its own clip.
- **GPU instancing:** objects sharing the same mesh data, all children of one parent, no children of their own → `EXT_mesh_gpu_instancing` when the export option is on.
- Can write Draco compression and WebP textures directly, but prefer exporting plain and running `gltf-transform` afterwards (one repeatable pipeline).

## FBX export (for Unity projects)

Apply transforms first; set *Apply Scalings* to "FBX All", Forward −Z, Up Y, tick *Apply Transform*; export only selected objects; include armature + baked animation for characters. Check the result in Unity is scale 1 and rotation 0.

**Rigged characters:** before exporting either format, run the rig check in `character-rigging-retargeting` (`rig_check.py`): weights normalised, max 4 per vertex, no unweighted vertices, bends tested, GLB re-import confirms the skin.

## Blender MCP (AI drives Blender)

There is also an **official** Blender Lab connector (Claude Desktop → Connectors → Blender, add-on from blender.org/lab/mcp-server). It uses the same port 9876 as the community add-on below, so run one, never both. For the full AI modeling workflow (parts.json, staged builds, gap check, headless bpy) see `blender-ai-modeling`.

Project: `ahujasid/blender-mcp` (package now `mcp-for-blender`). An addon runs a socket server inside Blender (default port 9876); an MCP server connects any AI client (Claude Desktop/Code, Codex, Cursor, VS Code…) to it.

Setup:
```bash
uvx mcp-for-blender setup                 # installs uv if needed, configures clients and the addon
# or manually:
claude mcp add blender uvx mcp-for-blender
codex mcp add blender -- uvx mcp-for-blender
uvx mcp-for-blender install-addon
```
Install uv with its official installer (not `pip install uv`). Restart the AI app after setup. In Blender press N → *MCP for Blender* tab → Start MCP Server if it isn't running. Don't run `uvx mcp-for-blender` yourself in a terminal; the client launches it. GUI apps may not find `uvx` → put its full path in the config.

What it can do: inspect the scene, create/move/modify objects and materials, run arbitrary Python in Blender (`execute_blender_code`), take viewport screenshots, pull assets from Poly Haven (CC0 HDRIs, textures, models), Sketchfab and Poly Pizza (low-poly), and generate models with paid AI services (Hyper3D Rodin, Meshy, Tripo, Hunyuan3D).

Good prompts: "Create a low-poly dungeon scene with a dragon guarding gold", "Use Poly Haven HDRIs and rocks for a beach", "Get the current scene info and make a three.js sketch of it", "Point the camera at the scene and make it isometric".

Safety and reliability:
- **Save the .blend before every AI session** — it runs arbitrary Python.
- `BLENDER_MCP_SAFE_MODE=1` blocks risky code (file access, running programs).
- Keep the addon on localhost; remote mode has no authentication.
- Break big asks into small steps; timeouts come from oversized requests. Restart both apps if the first command doesn't connect.
- Ask for 1k–2k Poly Haven textures; downloads freeze Blender's UI and size grows ~4× per resolution step.
- Check each downloaded model's licence before shipping (Poly Haven is CC0; Sketchfab varies).

Workflow that works: AI blocks out the scene and places assets → you fix proportions, pivots, UVs, colliders → export → `gltf-transform` → game.

## Blender 5.x scripting changes (old AI snippets break)

Most model-written bpy code is from Blender 4.x. On 5.x: `Action.fcurves`, `.groups` and `.id_root` are removed (slotted actions: prefer `obj.keyframe_insert(...)`, or create F-curves on the action's channelbag for its slot and set `animation_data.action_slot`); the compositor tree is `scene.compositing_node_group` (was `scene.node_tree`); Principled BSDF inputs are `"Emission Color"` and `"Specular IOR Level"`. Run scripts as `blender -b --factory-startup -P script.py --python-exit-code 1` so a Python error fails the run instead of exiting 0. More render and capture gotchas: `agent-3d-studio`. AI-generated meshes and their cleanup: `ai-3d-asset-generation`.

Headless tools that measure budgets, build LODs, export and re-import to check the file, and QA a mesh (Blender 5.2/5.3): the copied EL4CTEO skills, starting at `blender-core` (`blender-game-optimization`, `blender-export-pipelines`, `blender-asset-qa`).
