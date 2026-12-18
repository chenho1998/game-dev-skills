# Sources: character rigging and retargeting

Origin: an X post by @Maxdkhye (17 Dec 2026, in Chinese) on AI auto-rigging and animation retargeting. Read 18 Dec 2026.

| Source | Licence | Read |
|---|---|---|
| [VAST-AI-Research/SkinTokens](https://github.com/VAST-AI-Research/SkinTokens) (TokenRig) | MIT | README: method, requirements, demo flags, generation defaults |
| [VAST-AI-Research/UniRig](https://github.com/VAST-AI-Research/UniRig) | MIT | README: pipeline, inference scripts, inputs, limits |
| [zhan-xu/RigNet](https://github.com/zhan-xu/RigNet) | GPLv3 | README: setup, input requirements, output format |
| Godot docs, `tutorials/assets_pipeline/retargeting_3d_skeletons.rst` | CC BY 3.0 | BoneMap, SkeletonProfileHumanoid, Remove Tracks, Rest Fixer |
| The post's rig QA checklist and replies on foot sliding | — | turned into `rig_check.py` and the retargeting table |

`rig_check.py` is new code written for this repo (no code copied from the sources). Tested 18 Dec 2026 with bpy 5.0.1 on a generated two-arm rig, a deliberately broken copy (unweighted vertex → FAIL, exit 1) and its own GLB export re-imported.

## Left out on purpose

- Training code, datasets (Articulation-XL, RigNetv1), evaluation scripts and academic metrics
- SkinTokens' benchmark claims (98–133% better skinning, 17–22% better bones): the authors' own numbers, unverified
- UniRig's unreleased bone-attribute (stiffness) model
- Paid or hosted auto-rig services
