# game-dev-skills

Compressed, game-focused knowledge from 8 free tools, written as Claude Code / Codex skills. Only the parts that help build games were kept; install trivia, marketing and unrelated features were dropped.

Start with **`skills/web-3d-game-stack/SKILL.md`**. It routes to the rest.

| Skill | Source tool | What you get |
|---|---|---|
| [web-3d-game-stack](skills/web-3d-game-stack/SKILL.md) | all | stack map, pinned versions, asset pipeline, architecture rules, ship checklist |
| [react-three-fiber](skills/react-three-fiber/SKILL.md) | pmndrs/react-three-fiber | game loop, state, loading, instancing, LOD, performance scaling |
| [rapier-physics](skills/rapier-physics/SKILL.md) | dimforge/rapier + react-three-rapier | body types, colliders, jumping/gliding, character controller, sensors, layers, joints |
| [postprocessing](skills/postprocessing/SKILL.md) | pmndrs/postprocessing | bloom, tone mapping order, selective glow, effect order, cost control, look recipes |
| [three-mesh-bvh](skills/three-mesh-bvh/SKILL.md) | gkjohnson/three-mesh-bvh | fast raycasts on big maps, worker builds, pre-baked BVH, gotchas |
| [gltf-transform](skills/gltf-transform/SKILL.md) | donmccurdy/glTF-Transform | one-command optimise, game cautions, texture/geometry compression, batch script |
| [blender-for-games](skills/blender-for-games/SKILL.md) | blender/blender + ahujasid/blender-mcp | game-ready checklist, glTF and FBX export rules, AI-driven Blender setup and safety |
| [ai-agent-game-workflow](skills/ai-agent-game-workflow/SKILL.md) | openai/codex | repo setup and task loop so a coding agent builds a game reliably |
| [game-playtesting](skills/game-playtesting/SKILL.md) | microsoft/playwright + lymvista/DeskDive | agent playtest loop for web and Unity builds, bug report format, DeskDive safety notes |

## Use in a game repo

- **Claude Code:** copy `skills/*` into the game repo's `.claude/skills/`.
- **Codex:** point `AGENTS.md` at these files or paste the master skill's rules into it.
- **Unity projects** (e.g. Tapau Run): use `blender-for-games` (FBX section) and the asset-budget rules; the web libraries don't apply.

Sources and versions: [docs/sources.md](docs/sources.md).
