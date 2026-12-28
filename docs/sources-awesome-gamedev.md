# Sources: skills copied from awesome-gamedev-agent-skills

Origin: Chen shared https://gamedev-skills.github.io/awesome-gamedev-agent-skills/ on 16 Dec 2026. Repo: gamedev-skills/awesome-gamedev-agent-skills, commit 70affc7 (16 Dec 2026), Apache-2.0. Its notice says the skills are original works written from engine and platform docs; its version table says engines were checked on 16 Dec 2026 (Unity 6.7 LTS for new projects, 6.3 LTS still supported).

Copied unchanged, each folder whole (SKILL.md plus any references, scripts, assets and agents files): unity-csharp-scripting, unity-input-system, unity-physics, unity-navmesh, unity-scriptableobjects, unity-build-pipeline, unity-build-size, unity-animation, game-feel, audio-design, save-systems, game-ui-ux, performance-optimization, ai-behavior-trees-utility-ai, game-ai, procedural-gen, create-game-assets, card-game, web-game-playtest, steam-publish, itch-publish, prototype-fast, game-docs, game-loop.

The upstream LICENSE and NOTICE are in third_party/awesome-gamedev-agent-skills/.

## Left out on purpose

- Godot (16), Unreal (6), Roblox (8), Bevy, Defold, LÖVE, pygame, Ebitengine: engines not used in these projects.
- Phaser, PixiJS and three.js skills: the web games here are React and DOM, and the 3D stack already has its own skills (React Three Fiber).
- Genre skills for FPS, platformer, puzzle, roguelike, RPG, survival, tower defense and visual novel; camera, dialogue, input, level design, physics tuning, shader and visuals skills; game-jam; unity-tilemap-2d; the router (it routes to all 82 skills). All are in the full set if needed later.

## Update 22 Dec 2026

Checked upstream at `2edd54a` (release 3.1.0, 21 Dec 2026). Of the copied skills only `game-loop` changed: it now resumes a run from its journal in a new chat (`scripts/game_loop.py status` reads `.game-loop/journal`) and ends a hand-over with a resume line. Copied again unchanged. The other change upstream was to `godot-multiplayer`, which was not copied. No new skills were added upstream.

## Licence files (28 Dec 2026)

Each copied folder now also holds the upstream LICENSE and NOTICE, as Apache-2.0 asks when the files are passed on, so a skill copied on its own keeps its licence.
