"""Find parts that float: compare each part's bounding box with the part it sits "on".

    python gap_check.py parts.json out/grey.blend      (or: blender -b file.blend --python gap_check.py -- parts.json)
Prints one GAP line per floating part, then PARTS n GAPS n. Exit code 1 if any gap.
Also flags OVERLAP when a part sinks more than 5 mm into its support (often a wrong number).
Object names in Blender must match the keys in parts.json; 1 Blender unit = 1 metre.
Bounding boxes are rectangles: for curved or tilted parts, 0 gaps means "probably touching".
"""
import json, sys
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
parts = json.load(open(args[0]))
if len(args) > 1:
    bpy.ops.wm.open_mainfile(filepath=args[1])


def bounds(o):
    c = [o.matrix_world @ Vector(v) for v in o.bound_box]
    return [min(p[i] for p in c) for i in range(3)], [max(p[i] for p in c) for i in range(3)]


bpy.context.view_layer.update()
bad = 0
for name, p in parts.items():
    if not p.get("on"):
        continue
    if name not in bpy.data.objects or p["on"] not in bpy.data.objects:
        print("MISSING", name, "or", p["on"]); bad += 1; continue
    (a0, a1), (b0, b1) = bounds(bpy.data.objects[name]), bounds(bpy.data.objects[p["on"]])
    gap = max(max(a0[i] - b1[i], b0[i] - a1[i]) for i in range(3)) * 1000  # mm; >0 = apart
    if gap > 0.01:
        bad += 1
        print("GAP", name, "->", p["on"], round(gap, 2), "mm")
    elif gap < -5:
        print("OVERLAP", name, "->", p["on"], round(-gap, 1), "mm (check the numbers)")
grounded = [n for n, p in parts.items() if not p.get("on")]
for n in grounded:
    if n in bpy.data.objects:
        z = bounds(bpy.data.objects[n])[0][2] * 1000
        if abs(z) > 0.01:
            bad += 1
            print("NOT ON GROUND", n, round(z, 2), "mm")
print("PARTS", len(parts), "GAPS", bad)
sys.exit(1 if bad else 0)
