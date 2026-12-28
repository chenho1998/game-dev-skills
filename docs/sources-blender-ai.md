# Sources: AI modeling in Blender

Origin: X article by @ditherxyz, "Claude + Blender: The Full 3D Guide" (23 Dec 2026), shared by Chen on 27 Dec 2026 and read the same day. It credits @semichenkko's earlier Blender + Claude guide for its structure.

Kept: the two connection modes and their setup, how to split work between a strong and a cheaper model, the CLAUDE.md rules, measurable-reference and parts.json prompts, the three build passes, the gap-check idea, scene-scale tips, file safety, and the troubleshooting list.

New in this repo: `build.py` (builds parts.json in grey/bevel/final stages, renders a check image, exports GLB) and `gap_check.py` (support gaps, floor contact, sunk parts, missing objects, exit code). On 28 Dec 2026, in a licence review, `gap_check.py` was rewritten from scratch because its first version reused the article's 20-line script almost line for line, and the article has no licence. The project rules, the three prompts and the example model were rewritten in our own words too (the example is now an original 11-part toolbox instead of the article's boombox measurements). Tested 28 Dec 2026 with bpy 5.3.1 on Python 3.13: 356 → 2,708 triangles grey → bevel, `RESULT parts=11 problems=0`; raising the handle 2 cm printed `GAP handle -> bracket_l 20.0` and exited 1; lifting a skid 1 cm and pulling the label off printed `FLOOR skid_r 10.0` and `GAP label -> base 5.0`. The "From pretty model to game asset" section is game guidance added here; the article is about renders.

## Left out on purpose

- Benchmark scores, token prices and per-model claims (the author's figures, change often, and unverified)
- Showcase numbers (1.3 M-polygon street, 7.6 M-polygon car): renders, not game assets
- The official connector's install steps were taken from the article as written; the author says they didn't run that connector themselves, and neither did we
