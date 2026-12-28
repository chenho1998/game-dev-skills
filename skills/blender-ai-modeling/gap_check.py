"""Check that every part in parts.json touches the part it rests on, and that floor parts touch Z = 0.

    python gap_check.py parts.json out/grey.blend
    blender -b out/grey.blend --python gap_check.py -- parts.json

For each part with an "on" support it measures the distance between the two parts' world-space
boxes. Output lines:
    GAP <part> -> <support> <mm>        the part floats (exit code 1)
    SUNK <part> -> <support> <mm>       the part sinks more than 5 mm into its support (warning only)
    FLOOR <part> <mm>                   a floor part (on: null) is above or below Z = 0 (exit code 1)
    MISSING <name>                      a name in parts.json has no Blender object (exit code 1)
    RESULT parts=<n> problems=<n>
Object names must match parts.json keys; 1 Blender unit = 1 m. Boxes are axis-aligned, so for
round or tilted parts "no gap" means "boxes touch": look at a close render too.
"""
import json
import sys

import bpy
from mathutils import Vector

TOUCH_MM = 0.01   # closer than this counts as touching
SINK_MM = 5.0     # deeper than this is probably a wrong number


def world_box(obj):
    """Axis-aligned min and max corners of obj in world space, in metres."""
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    lo = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    hi = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    return lo, hi


def separation_mm(box_a, box_b):
    """Largest per-axis distance between two boxes: > 0 apart, 0 touching, < 0 overlapping."""
    (alo, ahi), (blo, bhi) = box_a, box_b
    per_axis = [max(blo[i] - ahi[i], alo[i] - bhi[i]) for i in range(3)]
    return max(per_axis) * 1000.0


def main(argv):
    rest = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    if not rest:
        sys.exit(__doc__)
    with open(rest[0]) as fh:
        parts = json.load(fh)
    if len(rest) > 1:
        bpy.ops.wm.open_mainfile(filepath=rest[1])
    bpy.context.view_layer.update()

    objects = bpy.data.objects
    problems = 0
    for name in parts:
        if name not in objects:
            print("MISSING", name)
            problems += 1
    for name, spec in parts.items():
        if name not in objects:
            continue
        support = spec.get("on")
        box = world_box(objects[name])
        if support is None:
            floor_mm = box[0].z * 1000.0
            if abs(floor_mm) > TOUCH_MM:
                print("FLOOR", name, round(floor_mm, 2))
                problems += 1
            continue
        if support not in objects:
            continue  # already reported as MISSING
        dist = separation_mm(box, world_box(objects[support]))
        if dist > TOUCH_MM:
            print("GAP", name, "->", support, round(dist, 2))
            problems += 1
        elif dist < -SINK_MM:
            print("SUNK", name, "->", support, round(-dist, 1))
    print(f"RESULT parts={len(parts)} problems={problems}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
