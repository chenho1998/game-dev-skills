# Sources: 3D game studio list and agent studio

Origin: X post by @m4lkxx (26 Dec 2026), a list of 20 open-source repos "to feed Claude Code" for 3D games, which quotes the author's X article "Claude Opus 5.6: How to Build a 3D Motion Studio (Full Setup)" (22 Dec 2026). Shared by Chen on 27 Dec 2026; post, article and each linked repo read the same day (READMEs, docs pages, npm packages).

All skills below are written in our own words from those sources; no files were copied, so no licence files were added to third_party/. Code snippets are our own and were checked against the installed packages.

## The 20 repos and what happened to each

| # | Repo | Licence | Result |
|---|---|---|---|
| 1 | anthropics/claude-code | see repo | already covered by `ai-agent-game-workflow`; agent setup ideas went into `agent-3d-studio` |
| 2 | anthropics/skills | Apache-2.0 (most) | skipped: example skills for documents, design and testing, none game-specific (the post's "3D workflows and game loops" description doesn't match the repo) |
| 3 | modelcontextprotocol/servers | see repo | skipped: general reference MCP servers (filesystem, git, fetch, memory, time), nothing game-specific |
| 4 | mrdoob/three.js | MIT | already covered; refreshed: three 0.188 is latest, pin 0.187 for postprocessing; Timer/PCFShadowMap/WebGPU init notes (checked in the 0.187 source) |
| 5 | pmndrs/react-three-fiber | MIT | already covered (`react-three-fiber`); version re-checked (9.8.2) |
| 6 | pmndrs/drei | MIT | **new** `drei-game-helpers` (drei 10.7.9) |
| 7 | playcanvas/engine | MIT | in **new** `game-engine-choice` |
| 8 | BabylonJS/Babylon.js | Apache-2.0 | in `game-engine-choice` |
| 9 | godotengine/godot | MIT | in `game-engine-choice` (full Godot skills live in awesome-gamedev, not copied) |
| 10 | bevyengine/bevy | MIT / Apache-2.0 | in `game-engine-choice` |
| 11 | ahujasid/mcp-for-blender | MIT | already covered in `blender-for-games`; README re-checked, nothing new for games |
| 12 | CoplayDev/unity-mcp | MIT | **new** `unity-mcp` (v10.3.0, tool catalog and tool-groups guide) |
| 13 | Coding-Solo/godot-mcp | MIT | in `game-engine-choice` |
| 14 | dimforge/rapier | Apache-2.0 | already covered (`rapier-physics`); @react-three/rapier 2.2.0 re-checked |
| 15 | Tencent-Hunyuan/Hunyuan3D-2 | Tencent Hunyuan 3D 2.0 Community Licence | **new** `ai-3d-asset-generation`; licence terms summarised there (territory excludes EU, UK, South Korea; 1 M MAU clause) |
| 16 | VAST-AI-Research/UniRig | MIT | already covered (`character-rigging-retargeting`) |
| 17 | pmndrs/postprocessing | Zlib | already covered (`postprocessing`); 6.39.6 still needs three < 0.188 |
| 18 | Alchemist0823/three.quarks | MIT | **new** `three-quarks-vfx` (0.18.0; spark snippet type-checked with tsc and run in Node: 21 live particles after 10 frames) |
| 19 | Tonejs/Tone.js | MIT | **new** `tonejs-game-music` (15.1.22; all API calls in the skill type-checked; `now()` vs `immediate()` lookahead checked in the package source) |
| 20 | microsoft/playwright | Apache-2.0 | already covered (`game-playtesting`, `web-game-playtest`) |

## The article

Kept (adapted from films to games): the level ladder, lean CLAUDE.md blocks, facts vs choices, real-time vs offline, engine per job, the seek contract and timing.json, frame 1 as thumbnail, look-before-render passes, agent roster with owned files and per-agent effort, numeric animation rules, blind A/B reviewer, draw-on-the-frame notes, measuring scripts, long-run controls and walls, debrief, Blender 5 / three.js / FFmpeg gotchas, three prompts rewritten for games.

Checked against Anthropic's "Prompting Claude Opus 5.6" page: the `Make visuals look better.` phrase and its 15–40% token cost, and the "treat other agents' warnings as things to check" guidance, are there. The checking-budget block and the "aim for about 60 minutes" deadline advice are not on that page; the skill credits them to the article. Blender 5.0 removals (`Action.fcurves`, `scene.node_tree` → `compositing_node_group`) checked in Blender's 5.0 API change log; the EEVEE engine id rename is the article's claim, not checked.

New here: `frame_checks.py` (probe, same, seam, flicker, sheet), written from scratch; the article's own probe and seam scripts carry no licence and were not copied. Tested 27 Dec 2026 on synthetic frames (results in the skill). The replay/capture-mode idea for games and the in-game vs trailer loudness split are added here.

## Left out on purpose

- Benchmark tables, model comparisons, token prices, usage-promotion dates and build cost/time claims (change quickly, not about making games)
- Showcase posts and view counts
- The author's Telegram kit (contact, contact-check, hit-check scripts): not public in the article, not fetched
- Unreal 5.9 specifics: no Unreal game in use
