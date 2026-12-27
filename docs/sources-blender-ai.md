# Sources: AI modeling in Blender

Origin: X article by @ditherxyz, "Claude + Blender: The Full 3D Guide" (23 Dec 2026), shared by Chen on 27 Dec 2026 and read the same day. It credits @semichenkko's earlier Blender + Claude guide for its structure.

Kept: the two connection modes and their setup, how to split work between a strong and a cheaper model, the CLAUDE.md rules, measurable-reference and parts.json prompts, the three build passes, the gap-check idea, scene-scale tips, file safety, and the troubleshooting list.

New in this repo (written here, not copied): `build.py` (builds parts.json in grey/bevel/final stages, renders a check image, exports GLB) and `gap_check.py` (extended from the article's 20-line idea with missing-object, ground and overlap checks, and an exit code). Both tested 27 Dec 2026 with bpy 5.0.1 on Python 3.11 using `example/parts.json`: 9 parts, 332 → 2,332 triangles grey → bevel, 0 gaps; raising the handle 2 cm printed `GAP handle -> post_l 20.0 mm` and exited 1. The "From pretty model to game asset" section is game guidance added here; the article is about renders.

## Left out on purpose

- Benchmark scores, token prices and per-model claims (the author's figures, change often, and unverified)
- Showcase numbers (1.3 M-polygon street, 7.6 M-polygon car): renders, not game assets
- The official connector's install steps were taken from the article as written; the author says they didn't run that connector themselves, and neither did we
