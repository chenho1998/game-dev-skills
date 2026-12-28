---
name: character-rigging-retargeting
description: Rig 3D game characters (by hand or with AI auto-riggers UniRig, SkinTokens, RigNet), share animations across characters by retargeting, and check a rig with the bundled Blender script before export. Use when a character needs a skeleton or skin weights, an animation looks wrong on another character (twisted arms, foot sliding), or before exporting a rigged GLB/FBX.
---

# Character rigging and retargeting

An animatable character has four parts: **mesh** (the surface), **skeleton** (bones in a parent/child tree), **skinning** (which bones move each vertex, and how much) and **animation** (bone transforms over time). Most "the animation looks broken" bugs are skinning or rest-pose bugs, not animation bugs.

## Skin weight rules

- Linear blend skinning: a vertex moves by the weighted average of its bones. Elbow vertex = e.g. upper arm 0.4 + forearm 0.6.
- Weights per vertex must **sum to 1**. Blender normalises at runtime and the glTF exporter normalises on export, so a file can look fine in Blender and break elsewhere. Run Weights > Normalize All.
- **Max 4 influences per vertex** for glTF, three.js and most mobile pipelines (Unity defaults to 4 too). Weights > Limit Total (4), then Normalize All.
- No vertex with zero weight: it stays frozen in world space while the body moves.
- No bone pulling vertices far from itself (a hand bone weighting the hip). Usually from auto-weights on touching meshes; fix with weight paint or by separating the parts.
- Helper/control bones: untick **Deform** so they get no weights and are not exported as joints.
- Topology: give elbows, knees and shoulders 2 to 3 edge loops around the bend. Too few loops pinch; a hard hinge collapses the inner crease at 90°.

## AI auto-rigging: which tool

All three are free code and need a local NVIDIA GPU. None replaces a check of the result.

| Tool | Licence | Needs | Use when |
|---|---|---|---|
| [SkinTokens / TokenRig](https://github.com/VAST-AI-Research/SkinTokens) (VAST, 2025) | MIT | NVIDIA GPU ≥14 GB, Python 3.11+, CUDA 12.1+, uv, flash-attn. Try first on its [Hugging Face Space](https://huggingface.co/spaces/VAST-AI/SkinTokens) | Default pick. Generates skeleton and skin as one sequence, so skin matches skeleton; RL-tuned for bone-in-mesh, sparse weights and smooth bends. |
| [UniRig](https://github.com/VAST-AI-Research/UniRig) (Tsinghua + Tripo, SIGGRAPH 2025) | MIT | NVIDIA GPU ≥8 GB, Python 3.11, PyTorch | Smaller GPU, or you want to edit the skeleton between the two stages. Humans, animals and objects. |
| [RigNet](https://github.com/zhan-xu/RigNet) (SIGGRAPH 2020) | GPLv3 | Old stack (Python 3.7, PyTorch 1.12, CUDA 11.3), mesh decimated to 1K–5K verts, Maya for FBX | Learning how learned rigging works. Not for production; GPL code must not ship inside a game. |

**SkinTokens**
```bash
python demo.py --input char.glb --output char_rigged.glb --use_transfer   # keep original texture and scale
python demo.py --input char.glb --output out.glb --use_skeleton           # skin an existing skeleton
python demo.py --input char.glb --output out.glb --use_postprocess        # voxel cleanup of skin weights
```
Defaults that work: top_k 5, top_p 0.95, temperature 1.0, repetition_penalty 2.0, num_beams 10. Different seeds give different skeletons; generate a few and keep the best.

**UniRig** (three steps; merging the skeleton-only file gives no skinning)
```bash
bash launch/inference/generate_skeleton.sh --input char.glb --output char_skel.fbx --seed 42
bash launch/inference/generate_skin.sh    --input char_skel.fbx --output char_skin.fbx
bash launch/inference/merge.sh --source char_skin.fbx --target char.glb --output char_rigged.glb
```
Input obj, fbx, glb or vrm. Skin quality depends on the skeleton: if bones are missing (tail, wings, cape), fix the skeleton in Blender first, then run the skin step on the fixed FBX.

**After any auto-rig:** rename bones to your convention (or the engine's humanoid map), untick Deform on extras, normalise, limit to 4, then run `rig_check.py`.

## Retargeting: one animation, many characters

Same bone names are not enough. A run cycle shared across characters breaks when any of these differ:

| Difference | Symptom | Fix |
|---|---|---|
| Bone rest orientation (roll) | arms or legs twist | match rest rotations, or let the engine's humanoid map normalise them (Godot Rest Fixer, Unity Humanoid Avatar) |
| Rest pose (T vs A) | arms float up or clip into the body | make source and target the same pose; humanoid profiles expect T-pose |
| Hierarchy (extra spine or twist bones) | joints bend in the wrong place | map by role, not name; unmapped bones get no animation |
| Proportions (leg length, height) | feet slide, hips sink or float | animate only root/hips position, scale root motion by leg length, add foot IK |
| Stride vs move speed | foot sliding even with a good rig | drive playback speed from move speed (speed / stride length), or use root motion |
| Exporter axis conventions | whole character rotated or lying down | apply transforms before export; glTF is +Y up, +Z forward |

Rule of thumb: rotations retarget well, positions don't. Keep position tracks only on the root and hips.

**Godot 4** (advanced import, select Skeleton3D, Retarget section)

*The Godot steps are summarised and adapted from the Godot Engine documentation page "Retargeting 3D Skeletons" by Juan Linietsky, Ariel Manzur and the Godot community, licensed [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). Changes: shortened, reordered and combined with Unity and web notes.*
1. Set `bone_map` to a new BoneMap with `SkeletonProfileHumanoid`. Auto-mapping runs; red/magenta buttons mark missing or wrong parent mapping.
2. For a shared AnimationLibrary turn on Remove Tracks: Except Bone Transform, Unimportant Positions (keeps Root and Hips only), Unmapped Bones. Leave them off on a scene whose accessories animate.
3. Rename Bones and Unique Node (one `skeleton_name`) so track paths match across characters.
4. Rest Fixer brings the model to the profile's reference: T-pose, facing +Z, Y-up, +Y from parent to child joint, +X rotation bends like a muscle contracting. Use Apply Node Transforms, Normalize Position Tracks, Overwrite Axis and Fix Silhouette when the model does not match.

**Unity** (Tapau Run): set Rig to Humanoid and check the Avatar mapping turns all green; shared clips then retarget by muscle space. Use Generic only for non-humanoids, and then bone names and rests must match exactly. See `unity-animation`.

**Web (three.js / R3F):** no built-in humanoid retarget. Keep one skeleton for all characters that share animations, or retarget offline in Blender, then export GLB per character. `SkeletonUtils.retargetClip` exists but needs matching rests; check it on every character.

## Rig QA before export

`rig_check.py` (in this folder) checks a rig and writes a PASS/WARN/FAIL markdown report; exit code 1 on FAIL, so it can run in CI.

```bash
blender -b char.blend --python rig_check.py -- --out rig_report.md --glb char.glb
blender -b --python rig_check.py -- --input char_rigged.glb --out rig_report.md   # check an AI rig
# or, without Blender: python3.11 -m pip install bpy  →  python rig_check.py --input char.fbx
```

It checks: one root bone, humanoid bones found by name, left/right pairs, clean names, armature transform applied, T- vs A-pose, unweighted vertices, weights summing to 1, max 4 influences, vertex groups with no bone, deform bones with no weights, stray far-away influence, shoulder/elbow/knee bends at 45°, 90° and 120° (collapsed faces and stretched edges), and GLB export plus re-import (skin and bone count survive). It never saves your .blend. Bends are judged by numbers only: still look at the 90° pose yourself. Tested on Blender 5.0.1 (bpy) with a two-arm test rig; non-standard bone names may skip the bend test (it says so).

Acceptance before a character goes into the game: no FAIL; any WARN either fixed or written down with why; elbows and knees look right at 90° by eye; the shared run and idle play on the new character with no twist or foot sliding.

Related: `blender-for-games`, `blender-export-check` (export settings and a re-import check), `gltf-transform` (keep `--join`/`--flatten` off for skinned meshes found by name), `unity-animation`.

Generating the character mesh itself with AI (Hunyuan3D-2 and hosted tools) and cleaning it before rigging: `ai-3d-asset-generation`.

## Rigify to a game skeleton

Rigify gives animators IK, FK switches and nice controls, but exports hundreds of bones (MCH, ORG, WGT, controls). Games only need the deform bones (`DEF-`).
- Before export, keep only bones with Deform on. In the FBX/glTF exporter tick *Only Deform Bones*; for Unity also turn off *Add Leaf Bones*.
- Rigify's DEF chain is not one clean tree (some DEF bones parent to ORG bones). If an engine complains about the hierarchy, bake the animation to a plain deform-only armature (Bake Action with *Visual Keying*, *Clear Constraints*), then export that armature.
- Bake every clip (constraints and IK become plain keys); engines don't run Blender constraints.
- Keep names stable once clips exist: renaming a bone breaks every clip that targets it.

## Clip QA: `anim_check.py`

`rig_check.py` checks the rig; `anim_check.py` checks a clip on it. Same headless setup (`blender-headless`).

```bash
python anim_check.py -- --blend hero.blend --rig Rig --action Run --loop
python anim_check.py -- --blend hero.blend --rig Rig --action Walk --feet foot.L foot.R --contact-mm 20 --tol-mm 5
```
- `--loop`: the end hands over to the start (joint positions measured from the root bone, so clips with root motion still pass). A walk that "hitches" every cycle fails this.
- Pops: any joint that moves far more in one frame than it usually does (default 6× its median step), which catches a wrong key or a rotation flipping the long way round.
- `--feet`: while a foot is planted (within `--contact-mm` of its lowest height) it should not drift sideways; drift over `--tol-mm` is foot sliding. Use it on clips that move the rig forward; for in-place clips, check sliding in the engine with the real move speed instead.

Prints JSON, exit 1 on any problem. Tested 28 Dec 2026 (bpy 5.3.1): a clean arm loop passed; moving the last key gave a 684 mm loop gap; a one-frame bad key showed as a pop on frames 8 and 9; a foot dragged 30 cm while planted was flagged as `foot_slide 300 mm` and the still foot passed.

Comparing the exported GLB/FBX motion against the source, frame by frame: `blender-export-check`.
