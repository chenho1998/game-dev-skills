# Third-party notices and credits

This file lists where every skill in this repo comes from and under which terms. Checked 28 Dec 2026.

The repo's own [LICENSE](LICENSE) (MIT, © 2026 Chen Ho) covers everything written for this repo, including all skills in section 2. It does not replace the licences of the folders in section 1: each keeps its upstream licence.

## 1. Copied unchanged (their licence applies, and travels with the folder)

Each of these folders contains its upstream `LICENSE` (and `NOTICE` where the upstream has one), so the licence stays attached if you copy a single skill into another project. Do not remove those files.

| Skills | Upstream | Licence | Copyright |
|---|---|---|---|
| unity-csharp-scripting, unity-input-system, unity-physics, unity-navmesh, unity-scriptableobjects, unity-build-pipeline, unity-build-size, unity-animation, game-feel, audio-design, save-systems, game-ui-ux, performance-optimization, ai-behavior-trees-utility-ai, game-ai, procedural-gen, create-game-assets, card-game, web-game-playtest, steam-publish, itch-publish, prototype-fast, game-docs, game-loop | [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | Apache-2.0 (with NOTICE) | © 2026 Abhishek Barali and contributors |
| blender-core, blender-scene-setup, blender-hardsurface-modeling, blender-sculpting, blender-retopology-uv, blender-pbr-materials, blender-texture-baking, blender-geometry-nodes, blender-character-rigging, blender-animation, blender-game-optimization, blender-export-pipelines, blender-asset-qa, blender-environment-kits, blender-stylized-npr, blender-pipeline-automation | [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) | MIT | © 2026 EL4CTEO |

Repo-level copies: `third_party/awesome-gamedev-agent-skills/`, `third_party/blender-agent-skills/`.

## 2. Written for this repo from public sources (our own words and code, MIT © Chen Ho)

These skills summarise documentation and posts in new wording, with original code and examples. No files were copied. Facts, API names and ideas are not owned by anyone; the credits below are given because it is right, and because some licences ask for it.

| Skill | Based on | Source licence | Note |
|---|---|---|---|
| web-3d-game-stack, react-three-fiber, drei-game-helpers | pmndrs/react-three-fiber, pmndrs/drei docs | MIT | |
| rapier-physics | dimforge/rapier, pmndrs/react-three-rapier | Apache-2.0 / MIT | |
| postprocessing | pmndrs/postprocessing, react-postprocessing | Zlib / MIT | |
| three-mesh-bvh | gkjohnson/three-mesh-bvh | MIT | |
| gltf-transform | donmccurdy/glTF-Transform | MIT | |
| blender-for-games | KhronosGroup/glTF-Blender-IO exporter docs, ahujasid/blender-mcp README | Apache-2.0, MIT | |
| ai-agent-game-workflow | openai/codex docs | Apache-2.0 | |
| game-playtesting | microsoft/playwright, lymvista/DeskDive | Apache-2.0, MIT or Apache-2.0 | |
| character-rigging-retargeting | UniRig, SkinTokens (MIT), RigNet (GPL-3.0), Godot docs (CC BY 3.0) | see left | RigNet's code is not included; the Godot part carries a CC BY 3.0 attribution in the skill; `rig_check.py` is original |
| three-quarks-vfx | Alchemist0823/three.quarks | MIT | example code written and type-checked here |
| tonejs-game-music | Tonejs/Tone.js | MIT | |
| unity-mcp | CoplayDev/unity-mcp docs | MIT | |
| game-engine-choice | three.js, PlayCanvas, Babylon.js, Godot, Bevy, Coding-Solo/godot-mcp | MIT, MIT, Apache-2.0, MIT, MIT/Apache-2.0, MIT | |
| ai-3d-asset-generation | Tencent-Hunyuan/Hunyuan3D-2 README and licence | Tencent Hunyuan 3D 2.0 Community Licence | no Hunyuan code or weights included; the skill explains the licence limits for anyone who uses the model |
| motion-react, animejs, konva-canvas, lottie-web, gifenc-share-gifs, web-2d-game-motion | motion, anime.js, Konva, lottie-web, gifenc | MIT | |
| remotion-trailers | Remotion docs and remotion-dev/skills | Remotion licence (tool); skills repo shows no licence | rules re-stated in our own words; using Remotion itself needs a company licence above 3 people |
| game-engineering-rigor, game-perf-measurement, game-verification-harness | pstack by Lauren Tan, in cursor/plugins | MIT | licence copy in `third_party/pstack/` |
| blender-ai-modeling | X article by @ditherxyz, "Claude + Blender: The Full 3D Guide" (Dec 2026) | no licence (all rights reserved) | ideas only; rules, prompts, example model, `build.py` and `gap_check.py` are original (rewritten 28 Dec 2026) |
| agent-3d-studio | X article by @m4lkxx, "3D Motion Studio" (Dec 2026); Anthropic's Opus 5.6 prompting guide | no licence / Anthropic docs | ideas only, wording and `frame_checks.py` original; one short tested phrase from Anthropic's guide is quoted as such |
| game-audio | X article by @benshandebiao on Don't Starve's music | no licence | method in our own words; Don't Starve is a trademark of Klei Entertainment, named only to credit the analysis |
| game-art-style | X post by @luxiya0102 | no licence | |
| game-idea-research | X post by @huawei6868 | no licence | |
| game-launch-playbook | X article by @tracyyun66 | no licence | |

Lists of repos shared by @Gal1an0, @Ethanm876, @Maxdkhye and @m4lkxx pointed to the sources above; nothing was taken from the posts themselves beyond which tools to look at.

## 3. Using the tools these skills describe

The skills are notes, but the tools they point to have their own terms when you use them in a game:
- **Hunyuan3D-2**: its licence does not cover the EU, UK or South Korea (outputs included) and needs a separate licence above 1 million monthly users. Prototypes only for a worldwide game.
- **RigNet**: GPL-3.0; shipping its code inside a game would make the game GPL.
- **Remotion**: free for individuals and companies of up to 3 people.
- **Hosted AI generators** (Tripo, Meshy, Rodin, fal) and asset sites (Sketchfab): per-service terms and per-asset licences; Poly Haven assets are CC0.

Product names (Unity, Unreal Engine, Godot, Blender, Claude, Steam, itch.io and others) are trademarks of their owners and are used only to describe compatibility.
