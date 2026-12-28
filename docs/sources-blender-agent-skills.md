# Sources: Blender agent skills (EL4CTEO/blender-skills)

Origin: github.com/EL4CTEO/blender-skills ("Blender Agent Skills"), MIT, by EL4CTEO and contributors. Shared by Chen on 28 Dec 2026 and reviewed the same day at release 2.1.3 (26 Dec 2026), main branch.

What it is: 28 Agent Skills and about 45 headless tools for Blender 5.2 LTS and 5.3, run through one runner (`skills/blender-core/scripts/run_in_blender.py`) that starts Blender in the background, one process per call, and returns JSON. Each skill folder carries its own copy of the shared helper `_bpyx.py`, so skills work when installed alone. Also ships a Claude Code / Codex plugin, an npm installer and a test suite run against real Blender builds.

Copied unchanged (folder names kept, so the runner finds sibling skills): blender-core, blender-scene-setup, blender-hardsurface-modeling, blender-sculpting, blender-retopology-uv, blender-pbr-materials, blender-texture-baking, blender-geometry-nodes, blender-character-rigging, blender-animation, blender-game-optimization, blender-export-pipelines, blender-asset-qa, blender-environment-kits, blender-stylized-npr, blender-pipeline-automation. Licence: third_party/blender-agent-skills/LICENSE.

Left out: rendering, compositing, lighting-lookdev, camera-framing, video-editing, weather-fx, simulation, clothing, hair-grooming, facial-shapekeys, gaussian-splats, addon-development (film, product shots or special cases). Install the full set with `/plugin marketplace add EL4CTEO/blender-skills` if one is needed.

Checked: read the README, AGENTS.md, CHANGELOG and the game-optimization skill in full; searched every copied script for network access, file deletion and shell calls (none found besides the runner starting Blender, and `wslpath` on Windows/WSL).

Not checked: the tools were not run. Blender itself can't be downloaded in this environment, and running the repo's scripts here was stopped by a safety check. The repo's own test suite runs them against real Blender 5.2/5.3 builds; run `python skills/blender-core/scripts/run_in_blender.py --tool qa_check --require-pass -- --objects Cube` on your machine as a first check.

Overlap with skills already here: `blender-for-games` (rules, Blender MCP), `blender-ai-modeling` (parts.json workflow, `build.py`, `gap_check.py`) and `character-rigging-retargeting` (auto-rigger choice, `rig_check.py`) stay; the README says which to use when. `blender-game-optimization`'s budget table (web prop 10k / character 30k triangles, mobile 3k / 15k) is a planning default, as it says.

On 28 Dec 2026 each copied folder also got the upstream LICENSE file, so the licence stays with a skill copied on its own.
