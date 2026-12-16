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

## 2D games, game feel and promo media

For card, dice and party games in the browser (Snorefire, Last Chamber) and for trailers and share GIFs of any game, start with **`skills/web-2d-game-motion/SKILL.md`**.

| Skill | Source tool | What you get |
|---|---|---|
| [web-2d-game-motion](skills/web-2d-game-motion/SKILL.md) | all below | which tool for which job, versions, game feel recipes (flip, deal, dice, revolver, shake, score) |
| [motion-react](skills/motion-react/SKILL.md) | motiondivision/motion | layout moves between hand and table, enter/exit, springs, drag, `useAnimate` sequences |
| [animejs](skills/animejs/SKILL.md) | juliangarnier/anime | timelines, staggers, springs, draggable cards, SVG paths, tweening canvas objects |
| [konva-canvas](skills/konva-canvas/SKILL.md) | konvajs/konva | canvas card table, drag and drop with snapping, tweens, layer performance |
| [lottie-web](skills/lottie-web/SKILL.md) | airbnb/lottie-web | playing designer animations, segments per state, light builds, asset rules |
| [gifenc-share-gifs](skills/gifenc-share-gifs/SKILL.md) | mattdesl/gifenc | "share this round" GIFs from the browser, size and palette tips |
| [remotion-trailers](skills/remotion-trailers/SKILL.md) | remotion-dev/remotion + skills | trailers and store clips from React code, render commands, trailer recipe, licence note |

## Sound, art style, ideas and launch

Craft skills for any of the games, web or Unity. Not tied to one library.

| Skill | Source | What you get |
|---|---|---|
| [game-audio](skills/game-audio/SKILL.md) | Don't Starve music teardown (@benshandebiao) | sound brief, layered music that fades in on action, instrument "voices", stings, vintage filter, theme versions, Web Audio and Unity code, mobile rules |
| [game-art-style](skills/game-art-style/SKILL.md) | 10 art styles post (@luxiya0102) | 10 styles and what they suit, compare 3–5 styles on one screen, scoring and style sheet rules |
| [game-idea-research](skills/game-idea-research/SKILL.md) | publisher-watching routine (@huawei6868) | where to see what big publishers are testing, 15-minute routine, idea log, signal rule |
| [game-launch-playbook](skills/game-launch-playbook/SKILL.md) | ex-Tencent publisher's notes (@tracyyun66) | polish, tech then retention then money tests, analytics before testing, first players and the next batch |

## Use in a game repo

- **Claude Code:** copy `skills/*` into the game repo's `.claude/skills/`.
- **Codex:** point `AGENTS.md` at these files or paste the master skill's rules into it.
- **Unity projects** (e.g. Tapau Run): use `blender-for-games` (FBX section) and the asset-budget rules; the web libraries don't apply.

Sources and versions: [docs/sources.md](docs/sources.md) (3D), [docs/sources-2d-motion.md](docs/sources-2d-motion.md) (2D motion) and [docs/sources-game-craft.md](docs/sources-game-craft.md) (audio, art style, ideas, launch).
