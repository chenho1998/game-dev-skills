# game-dev-skills

61 skills that help a coding agent (Claude Code, Codex and others) build, check and ship games: web 3D and 2D games, card and party games, Unity, Blender assets, sound, game feel, playtesting and launch. Every skill is written for this repo and is under the MIT licence.

## Use in a game repo

```
git clone https://github.com/chenho1998/game-dev-skills
mkdir -p your-game/.claude/skills
cp -r game-dev-skills/skills/* your-game/.claude/skills/
```

- **Claude Code:** the copy above is enough; it loads a skill when the task needs it.
- **Codex and other agents:** point `AGENTS.md` at the skills folder, or paste the starting skill's rules into it.
- **Unity projects** (e.g. Tapau Run): use `unity-mcp` (agent drives the editor), the `unity-*` skills, `blender-for-games` (FBX section) and the asset-budget rules; the web libraries don't apply.

## Where to start

| Making | Start with |
|---|---|
| A 3D web game | [web-3d-game-stack](skills/web-3d-game-stack/SKILL.md) |
| A card, dice or party game in the browser | [web-2d-game-motion](skills/web-2d-game-motion/SKILL.md), then [card-game](skills/card-game/SKILL.md) |
| A Unity game | [unity-mcp](skills/unity-mcp/SKILL.md) and [unity-csharp-scripting](skills/unity-csharp-scripting/SKILL.md) |
| 3D models and assets in Blender | [blender-headless](skills/blender-headless/SKILL.md) and [blender-for-games](skills/blender-for-games/SKILL.md) |
| Picking an engine | [game-engine-choice](skills/game-engine-choice/SKILL.md) |
| A new idea, or making a game more fun | [game-idea-research](skills/game-idea-research/SKILL.md), [prototype-fast](skills/prototype-fast/SKILL.md), [game-feel](skills/game-feel/SKILL.md), [game-playtesting](skills/game-playtesting/SKILL.md) |
| Any non-trivial code change | [game-engineering-rigor](skills/game-engineering-rigor/SKILL.md) |
| Shipping | [game-launch-playbook](skills/game-launch-playbook/SKILL.md), [itch-publish](skills/itch-publish/SKILL.md), [steam-publish](skills/steam-publish/SKILL.md) |

## Web 3D games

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
| [blender-ai-modeling](skills/blender-ai-modeling/SKILL.md) | @ditherxyz Claude + Blender guide | AI builds models from code: measured reference, `parts.json`, grey/bevel/final passes, render-and-look, `gap_check.py` for floating parts, variants, whole scenes, render-to-game-asset checklist, tested `build.py` |
| [ai-agent-game-workflow](skills/ai-agent-game-workflow/SKILL.md) | openai/codex | repo setup and task loop so a coding agent builds a game reliably |
| [game-playtesting](skills/game-playtesting/SKILL.md) | microsoft/playwright + lymvista/DeskDive | agent playtest loop for web and Unity builds, bug report format, DeskDive safety notes |
| [character-rigging-retargeting](skills/character-rigging-retargeting/SKILL.md) | UniRig, SkinTokens, RigNet + Godot retargeting docs | skin weight rules, which AI auto-rigger to use, retargeting fixes (twisted arms, foot sliding) for Godot, Unity and web, `rig_check.py` Blender QA script with report |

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

## Blender headless tools for games

Our own Blender skills for running Blender without the window and checking assets before they go into a game. Every script is original, follows the same rules (args after `--`, one JSON result printed last, exit 0 pass / 1 problems / 2 bad input, never overwrites its input) and was tested with Blender 5.3 as the `bpy` Python package on 28 Dec 2026. Start with **`skills/blender-headless/SKILL.md`** for setup.

| Skill | Scripts | Use for |
|---|---|---|
| [blender-headless](skills/blender-headless/SKILL.md) | `scene_audit.py`, `batch.py` | run Blender headless (app or `pip install bpy`), audit units, scale, rotation, names, origins and missing images, run any script over a folder of files |
| [blender-game-qa](skills/blender-game-qa/SKILL.md) | `asset_qa.py`, `asset_stats.py`, `make_lods.py` | mesh health (holes, flipped faces, z-fighting, UVs, weights) with review renders, budgets for mobile/web/desktop, LOD copies |
| [blender-export-check](skills/blender-export-check/SKILL.md) | `export_check.py` | GLB/FBX export with settings that work in three.js and Unity, then re-import and compare, including skinned motion |
| [blender-uv-pbr-baking](skills/blender-uv-pbr-baking/SKILL.md) | `bake_maps.py`, `texel_density.py` | UV and texel density rules, materials that export, normal/AO/roughness bakes and ORM packing |
| [blender-procedural-kits](skills/blender-procedural-kits/SKILL.md) | `scatter.py`, `kit_check.py` | editable Geometry Nodes scatter, modular kit grid and seam checks, toon looks that survive export |

Clip checks (`anim_check.py`: loops, pops, foot sliding) live in `character-rigging-retargeting` next to `rig_check.py`.

Which Blender skill when: `blender-for-games` for the game-ready rules and Blender MCP setup; `blender-ai-modeling` for having an AI build a model from a measured parts list; `character-rigging-retargeting` for rigs and clips; the five above for headless checks and exports. Ideas for this set came from reviewing [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT); no text or code was taken from it.

## 3D game studio list and agent studio (from @m4lkxx)

From a list of 20 open-source repos for building 3D games with Claude and the author's "3D Motion Studio" article. Seven skills are new; the repos this repo already covered were re-checked instead of duplicated (see [docs/sources-3d-studio.md](docs/sources-3d-studio.md)).

| Skill | Source | What you get |
|---|---|---|
| [drei-game-helpers](skills/drei-game-helpers/SKILL.md) | pmndrs/drei | keyboard input read in the loop, follow camera, `useGLTF`/`useAnimations`, loading screen, shader warm-up, instancing, LOD, baked shadows, adaptive quality, labels |
| [three-quarks-vfx](skills/three-quarks-vfx/SKILL.md) | Alchemist0823/three.quarks | particle bursts, trails and editor-made effects, pooling, budgets, bloom pairing, R3F and WebGPU (snippet type-checked and run) |
| [tonejs-game-music](skills/tonejs-game-music/SKILL.md) | Tonejs/Tone.js | starting audio, instant hit sounds vs scheduled music, adaptive layers, stingers on the next bar, code-made engine sound, offline render for trailers |
| [unity-mcp](skills/unity-mcp/SKILL.md) | CoplayDev/unity-mcp | Claude drives the Unity Editor for Tapau Run: setup, tool groups, safe C# edits, tests, profiling, safety |
| [ai-3d-asset-generation](skills/ai-3d-asset-generation/SKILL.md) | Tencent-Hunyuan/Hunyuan3D-2 | image/text to 3D, which model for which GPU, licence traps (not valid in EU/UK/South Korea), cleanup checklist before an AI mesh enters a game |
| [game-engine-choice](skills/game-engine-choice/SKILL.md) | three.js, PlayCanvas, Babylon.js, Godot + Godot MCP, Bevy | which engine for which game, what an agent can drive in each, traps |
| [agent-3d-studio](skills/agent-3d-studio/SKILL.md) | @m4lkxx "3D Motion Studio" article | lean CLAUDE.md, engine per job, one clock (seek contract, replays, timing.json), agent roster with file ownership, blind A/B reviewer, long-run walls, debrief, tool gotchas, tested `frame_checks.py` |


## Engineering rigor (from pstack)

How to change a game codebase carefully, adapted for games from Lauren Tan's (poteto) [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT, licence in [third_party/pstack](third_party/pstack/)). Start with **`skills/game-engineering-rigor/SKILL.md`** for any non-trivial change.

| Skill | From pstack | What you get |
|---|---|---|
| [game-engineering-rigor](skills/game-engineering-rigor/SKILL.md) | poteto-mode playbooks, principles, blast-radius, tdd, correct | playbooks for bug, feature, prototype, refactor; data shape first; root-cause fixes; prove on the real build; blast-radius check before merge |
| [game-perf-measurement](skills/game-perf-measurement/SKILL.md) | benchmark-checklist, perf and hillclimb playbooks | 7 questions before trusting a number, fix order, one-change-at-a-time loop with `decision.tsv` |
| [game-verification-harness](skills/game-verification-harness/SKILL.md) | create-verification-skill | generate a `verify-<game>` skill per repo: launch, doctor, drive, evidence, cleanup, feature map |

## Unity, systems, card games and shipping

24 skills written for this repo on 28 Dec 2026, aimed at Chen's games (Tapau Run in Unity, web games in TypeScript, the card and party games). They replace skills that were first copied from [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) (Apache-2.0); only the topic list was kept from those, and the text, code and examples are new. 18 bundled scripts (TypeScript modules with Node tests, Python checkers) were each tested; what each test showed is written in its skill and in [docs/sources-awesome-gamedev.md](docs/sources-awesome-gamedev.md). The TypeScript files run directly with Node 22.18+ (`node file.test.ts`).

| Area | Skills | Use for |
|---|---|---|
| Unity (Tapau Run, Unity 6 LTS) | [unity-csharp-scripting](skills/unity-csharp-scripting/SKILL.md), [unity-input-system](skills/unity-input-system/SKILL.md), [unity-physics](skills/unity-physics/SKILL.md), [unity-navmesh](skills/unity-navmesh/SKILL.md), [unity-scriptableobjects](skills/unity-scriptableobjects/SKILL.md), [unity-animation](skills/unity-animation/SKILL.md), [unity-build-pipeline](skills/unity-build-pipeline/SKILL.md), [unity-build-size](skills/unity-build-size/SKILL.md) | scooter and traffic physics, NPC walking, input, data assets, animation, builds and their size |
| Card and party games (Snorefire, Kitten Boom, Last Chamber) | [card-game](skills/card-game/SKILL.md), [ai-behavior-trees-utility-ai](skills/ai-behavior-trees-utility-ai/SKILL.md), [game-ai](skills/game-ai/SKILL.md), [procedural-gen](skills/procedural-gen/SKILL.md) | cards as data with one effect interpreter, seeded shuffles, bots that pick moves by score |
| Any game | [game-feel](skills/game-feel/SKILL.md), [audio-design](skills/audio-design/SKILL.md), [game-ui-ux](skills/game-ui-ux/SKILL.md), [save-systems](skills/save-systems/SKILL.md), [performance-optimization](skills/performance-optimization/SKILL.md), [create-game-assets](skills/create-game-assets/SKILL.md) | juice, mixing and loudness, HUD and menus, safe saves, frame budget, consistent assets with licence records |
| Workflow and shipping | [game-loop](skills/game-loop/SKILL.md), [prototype-fast](skills/prototype-fast/SKILL.md), [game-docs](skills/game-docs/SKILL.md), [web-game-playtest](skills/web-game-playtest/SKILL.md), [itch-publish](skills/itch-publish/SKILL.md), [steam-publish](skills/steam-publish/SKILL.md) | idea to playable build, quick tests, a design doc kept in sync, browser playtests, itch.io and Steam uploads |

Where these overlap with the skills above: use `game-audio` for small-game music rules and `audio-design` for buses, loudness and ducking; `game-playtesting` for the agent playtest loop and Unity, `web-game-playtest` for its ready-made browser script; `web-2d-game-motion` for card and dice animation, `game-feel` for engine-neutral juice. Bundled Python and Node scripts run locally with no network access; read one before running it.

## Sources

Sources and versions: [docs/sources.md](docs/sources.md) (3D), [docs/sources-2d-motion.md](docs/sources-2d-motion.md) (2D motion), [docs/sources-game-craft.md](docs/sources-game-craft.md) (audio, art style, ideas, launch), [docs/sources-rigging.md](docs/sources-rigging.md) (rigging), [docs/sources-pstack.md](docs/sources-pstack.md) (engineering rigor), [docs/sources-blender-ai.md](docs/sources-blender-ai.md) (AI modeling), [docs/sources-3d-studio.md](docs/sources-3d-studio.md) (3D studio list and article), [docs/sources-blender-agent-skills.md](docs/sources-blender-agent-skills.md) (Blender headless tools) and [docs/sources-awesome-gamedev.md](docs/sources-awesome-gamedev.md) (Unity, systems and shipping skills).

## Licences and credits

Every skill in this repo is written for it and is under the [MIT licence](LICENSE), © 2026 Chen Ho. No skill folder is a copy of another project's files. The one third-party file kept is pstack's MIT licence in `third_party/pstack/`, for the three skills adapted from it. Where each skill's ideas came from, and the licences of those sources, is listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
