"""Audit a .blend for things that break game exports. Prints one JSON object; exit 0 = clean, 1 = problems, 2 = bad input.

    python scene_audit.py --blend level.blend [--objects A B] [--max-dim 50]
    blender -b level.blend -P scene_audit.py -- [--objects A B]

Checks per mesh/armature object: unapplied scale or rotation, negative scale, origin far from
the geometry, object below the floor, missing or packed-missing image files, non-metric units,
duplicate-looking names (Cube.001), empty mesh data, and size outside 1 mm .. --max-dim metres.
"""
import argparse, json, os, sys
import bpy
from mathutils import Vector


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", help="open this file first (needed when run with the bpy package)")
    p.add_argument("--objects", nargs="*", help="only these objects (default: all meshes and armatures)")
    p.add_argument("--max-dim", type=float, default=50.0, help="largest believable size in metres")
    return p.parse_args(argv)


def world_bounds(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    return lo, hi


def main():
    a = cli()
    if a.blend:
        if not os.path.isfile(a.blend):
            print(json.dumps({"pass": False, "error": f"no such file: {a.blend}"})); return 2
        bpy.ops.wm.open_mainfile(filepath=a.blend)
    bpy.context.view_layer.update()
    scene = bpy.context.scene
    issues, report = [], {"file": bpy.data.filepath or "(unsaved)", "blender": bpy.app.version_string}

    us = scene.unit_settings
    report["units"] = {"system": us.system, "scale_length": round(us.scale_length, 6)}
    if us.system != "METRIC" or abs(us.scale_length - 1.0) > 1e-6:
        issues.append({"object": None, "check": "units", "detail": "use Metric with Unit Scale 1.0 so 1 unit = 1 m in the engine"})

    names = a.objects or [o.name for o in bpy.data.objects if o.type in {"MESH", "ARMATURE"}]
    objs = []
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob is None:
            print(json.dumps({"pass": False, "error": f"no object named {n}"})); return 2
        objs.append(ob)

    for ob in objs:
        s, r = ob.scale, ob.rotation_euler
        if any(v < 0 for v in s):
            issues.append({"object": ob.name, "check": "negative_scale", "detail": "flips normals on export; apply scale and fix normals"})
        elif any(abs(v - 1) > 1e-4 for v in s):
            issues.append({"object": ob.name, "check": "unapplied_scale", "detail": f"scale {tuple(round(v, 4) for v in s)}: apply it (Ctrl+A)"})
        if ob.type == "MESH" and any(abs(v) > 1e-4 for v in r) and ob.parent is None:
            issues.append({"object": ob.name, "check": "unapplied_rotation", "detail": "rotation on a root mesh: apply it unless it is a deliberate pivot"})
        if "." in ob.name and ob.name.rsplit(".", 1)[-1].isdigit():
            issues.append({"object": ob.name, "check": "auto_name", "detail": "rename: engines and code look objects up by name"})
        if ob.type == "MESH":
            if len(ob.data.polygons) == 0:
                issues.append({"object": ob.name, "check": "empty_mesh", "detail": "mesh has no faces"})
                continue
            lo, hi = world_bounds(ob)
            size = hi - lo
            biggest = max(size)
            if biggest < 0.001 or biggest > a.max_dim:
                issues.append({"object": ob.name, "check": "size", "detail": f"largest side {biggest:.4f} m: check the scale"})
            centre = (lo + hi) / 2
            origin = ob.matrix_world.translation
            if (origin - centre).length > max(biggest, 0.01) * 2:
                issues.append({"object": ob.name, "check": "origin_far", "detail": f"origin {tuple(round(v, 3) for v in origin)} is far from the mesh"})
            if lo.z < -0.001 and ob.parent is None:
                issues.append({"object": ob.name, "check": "below_floor", "detail": f"lowest point z={lo.z:.3f} m"})

    for img in bpy.data.images:
        if img.source == "FILE" and not img.packed_file:
            path = bpy.path.abspath(img.filepath)
            if not os.path.isfile(path):
                issues.append({"object": None, "check": "missing_image", "detail": f"{img.name}: {img.filepath}"})

    report.update({"objects_checked": [o.name for o in objs], "issues": issues, "pass": not issues})
    print(json.dumps(report, indent=1))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
