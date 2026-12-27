---
name: unity-mcp
description: Let Claude Code or Codex drive the live Unity Editor (Unity 2021.3 LTS to 6.x) through MCP for Unity (CoplayDev/unity-mcp) - set up, pick tool groups, edit C# safely, read the console, run tests, profile and build. Use for Tapau Run or any Unity project when an AI agent should change scenes, scripts or assets in the editor instead of only editing files.
---

# MCP for Unity (AI drives the Unity Editor)

MCP for Unity (MIT, CoplayDev, maintained by Aura; v10.3.0, Oct 2026) is a Unity package plus a Python MCP server. Any MCP client (Claude Code, Codex, Cursor, VS Code) gets ~50 tools to create GameObjects, edit scripts, manage assets and run tests in an open editor. Not affiliated with Unity Technologies.

Pair with the Unity skills copied from awesome-gamedev (`unity-csharp-scripting`, `unity-physics`, `unity-build-pipeline`…) for what the code should look like; this skill is about the bridge.

## Setup (once per project)

Needs Unity 2021.3 LTS → 6.x and Python 3.10+ through `uv` (official installer, as for Blender MCP).

1. Unity → Package Manager → Add package from git URL: `https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#v10.3.0` (pin a release tag, not `#main`, so the editor package and server don't drift; or `openupm add com.coplaydev.unity-mcp`).
2. `Window → MCP for Unity → Configure All Detected Clients`, then restart the AI app.
3. Test with a throwaway prompt: "Create a cube at the origin and add a Rigidbody". Undo it.

Commit the project before the first agent session and work on a branch: the agent writes straight into `Assets/`, scenes and project settings.

## Tool groups: turn on only what the task needs

Only `core` is on at start (scenes, GameObjects, components, scripts, assets, materials, prefabs, physics settings, cameras/Cinemachine, graphics/URP volumes, packages, builds, console). Every visible tool costs tokens on every call, and overlapping tools confuse the model.

| Group | Turn on for | Note |
|---|---|---|
| `testing` | `run_tests` + `get_test_job` (async: start, then poll) | turn on for any code change |
| `animation` | Animator controllers, AnimationClips, sprite-sheet slicing | |
| `vfx` | ParticleSystem, VFX Graph, Line/Trail renderers, shaders, procedural textures | |
| `ui` | UI Toolkit (UXML, USS, UIDocument) | |
| `profiling` | Profiler sessions, counters, memory snapshots, Frame Debugger | pair with `game-perf-measurement` |
| `docs` | `unity_docs`, `unity_reflect` (live API lookup) | stops the agent guessing APIs for your Unity version |
| `scripting_ext` | ScriptableObject assets; **`execute_code` runs any C# in the editor** | treat like Blender's `execute_blender_code`: read the code first |
| `probuilder` | in-editor modeling | needs `com.unity.probuilder` installed first |
| `asset_gen` | AI models/images/audio (Tripo, Meshy, Rodin, fal), Sketchfab import, Blender bridge | needs your own paid API keys; never turn on unasked |

Ask the agent to `manage_tools(action="activate", group="testing")`; `list_groups` shows state; `reset` returns to `core` only.

## Working rules for the agent

- **Edit C# with the structured tools.** Prefer `script_apply_edits` (method/class-level edits) over raw text edits, then `validate_script`, then `refresh_unity` to recompile, then `read_console` for errors. Never leave the editor with compile errors: Unity stops reloading and every later tool call misbehaves.
- **Batch.** Use `batch_execute` for many small scene edits (placing 30 traffic cones) instead of 30 round trips.
- **Find before you make.** `find_gameobjects` by name, tag, layer or component before creating, so it doesn't duplicate the player.
- **Prefabs over scene copies.** Change the prefab asset (`manage_prefabs`), not 40 scene instances.
- **Data in ScriptableObjects** (scooter stats, order payouts) so tuning doesn't need code edits; see `unity-scriptableobjects`.
- **Prove it in Play Mode and tests**, not by reading code: run EditMode/PlayMode tests through `testing`, read the console, and for feel changes play it yourself (`game-playtesting`).
- **Several editors open:** `set_active_instance` picks which one; otherwise tools hit the wrong project.
- **Don't let it run builds or install packages unasked.** `manage_build` and `manage_packages` change project-wide state; ask first.

## Safety

- The bridge can delete scripts and assets (`delete_script`, `manage_asset`). Commit often; git is the undo.
- `execute_code` and `execute_menu_item` can do anything the editor can. Read what it wants to run when it's not obvious.
- The remote-hosted server mode exposes the editor over the network; keep it local unless you set up its auth on purpose.
- Assets from `asset_gen` and Sketchfab carry their own licences and AI-disclosure duties (Steam asks); log them as in `create-game-assets`.

## Related bridges

Blender MCP (`blender-for-games`) does the same for Blender, and MCP for Unity's `blender_bridge` can pull from a running Blender. For Godot, see `game-engine-choice`.
