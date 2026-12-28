"""Export game assets to GLB (web) or FBX (Unity), import the file into an empty scene, and compare
it with the source. Prints JSON; exit 0 = the file matches, 1 = differences, 2 = bad input.

    python export_check.py --blend char.blend --objects Body Rig --format glb --out char.glb
    python export_check.py --blend scooter.blend --format fbx --out scooter.fbx [--samples 8] [--tol-mm 2]

Exports the listed objects (default: all meshes and armatures) with game settings: GLB with +Y up
and animations; FBX for Unity with -Z forward, +Y up, scale applied, no leaf bones, baked
animation. Then it compares, object by object (matched by name): triangles, world size, material
count, UV map presence, deform bones, the active animation's length, and the world-space bounds and
centre of every skinned mesh at --samples frames spread over that animation (catches wrong weights,
scale or axis problems that a rest pose hides). Never touches the input file.
"""
import argparse, json, os, sys
import bpy
from mathutils import Vector


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--objects", nargs="*")
    p.add_argument("--format", choices=["glb", "fbx"], required=True); p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=6); p.add_argument("--tol-mm", type=float, default=2.0)
    return p.parse_args(argv)


def bounds(ob, dg):
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]
    me.calc_loop_triangles(); tris = len(me.loop_triangles); has_uv = bool(me.uv_layers)
    ev.to_mesh_clear()
    if not pts:
        return None
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    # exporters split vertices at UV seams and hard edges, so average unique positions only
    uniq = {(round(p.x, 5), round(p.y, 5), round(p.z, 5)) for p in pts}
    centre = Vector([sum(u[i] for u in uniq) / len(uniq) for i in range(3)])
    return {"lo": lo, "hi": hi, "centre": centre, "tris": tris, "uv": has_uv}


def active_action(arm):
    ad = arm.animation_data if arm else None
    return ad.action if ad and ad.action else None


def snapshot(names):
    """Measure the named objects in the current scene."""
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    data = {}
    arms = [bpy.data.objects[n] for n in names if bpy.data.objects[n].type == "ARMATURE"]
    for n in names:
        ob = bpy.data.objects[n]
        if ob.type == "ARMATURE":
            act = active_action(ob)
            data[n] = {"type": "ARMATURE", "deform_bones": sum(1 for b in ob.data.bones if b.use_deform),
                       "action_frames": (list(act.frame_range) if act else None)}
        elif ob.type == "MESH":
            b = bounds(ob, dg)
            data[n] = {"type": "MESH", "tris": b["tris"], "uv": b["uv"], "size": list(b["hi"] - b["lo"]),
                       "materials": len([s for s in ob.material_slots if s.material]),
                       "skinned": ob.find_armature() is not None, "frames": []}
    return data, arms


def sample_frames(data, names, arms, samples):
    sc = bpy.context.scene
    act = next((active_action(a) for a in arms if active_action(a)), None)
    if not act:
        return
    f0, f1 = act.frame_range
    # whole frames only: exporters bake one key per frame, so in-between times differ by design
    frames = sorted({int(round(f0 + (f1 - f0) * i / max(samples - 1, 1))) for i in range(samples)})
    for f in frames:
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for n in names:
            d = data.get(n)
            if d and d["type"] == "MESH" and d["skinned"]:
                b = bounds(bpy.data.objects[n], dg)
                d["frames"].append({"t": round((f - f0) / max(f1 - f0, 1e-6), 3), "lo": list(b["lo"]), "hi": list(b["hi"]), "centre": list(b["centre"])})


def find(name):
    """Imported objects keep their names, though an importer may add a .001 suffix."""
    if name in bpy.data.objects:
        return name
    for o in bpy.data.objects:
        if o.name.split(".")[0] == name:
            return o.name
    return None


def main():
    a = cli()
    if not os.path.isfile(a.blend):
        print(json.dumps({"pass": False, "error": "no such file"})); return 2
    if os.path.abspath(a.out) == os.path.abspath(a.blend):
        print(json.dumps({"pass": False, "error": "--out must not be the .blend"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    names = a.objects or [o.name for o in bpy.data.objects if o.type in {"MESH", "ARMATURE"}]
    for n in names:
        if n not in bpy.data.objects:
            print(json.dumps({"pass": False, "error": f"no object {n}"})); return 2
    src, arms = snapshot(names)
    sample_frames(src, names, arms, a.samples)

    bpy.ops.object.select_all(action="DESELECT")
    for n in names:
        bpy.data.objects[n].select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[names[0]]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if a.format == "glb":
        bpy.ops.export_scene.gltf(filepath=a.out, export_format="GLB", use_selection=True,
                                  export_yup=True, export_animations=True, export_apply=True)
    else:
        bpy.ops.export_scene.fbx(filepath=a.out, use_selection=True, apply_scale_options="FBX_SCALE_ALL",
                                 axis_forward="-Z", axis_up="Y", add_leaf_bones=False, bake_anim=True,
                                 object_types={"MESH", "ARMATURE", "EMPTY"}, mesh_smooth_type="FACE")

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if a.format == "glb":
        bpy.ops.import_scene.gltf(filepath=a.out)
    else:
        bpy.ops.import_scene.fbx(filepath=a.out)
    mapping = {n: find(n) for n in names}
    missing = [n for n, m in mapping.items() if m is None]
    present = [m for m in mapping.values() if m]
    dst_raw, dst_arms = snapshot(present)
    sample_frames(dst_raw, present, dst_arms, a.samples)
    dst = {n: dst_raw[m] for n, m in mapping.items() if m}

    tol = a.tol_mm / 1000.0
    diffs = [{"object": n, "check": "missing_after_import"} for n in missing]
    for n, s in src.items():
        d = dst.get(n)
        if not d:
            continue
        if s["type"] == "ARMATURE":
            if s["deform_bones"] != d["deform_bones"]:
                diffs.append({"object": n, "check": "bones", "source": s["deform_bones"], "file": d["deform_bones"]})
            if bool(s["action_frames"]) != bool(d["action_frames"]):
                diffs.append({"object": n, "check": "animation", "source": s["action_frames"], "file": d["action_frames"]})
            elif s["action_frames"]:
                ls, ld = s["action_frames"][1] - s["action_frames"][0], d["action_frames"][1] - d["action_frames"][0]
                if abs(ls - ld) > 1.01:
                    diffs.append({"object": n, "check": "animation_length", "source_frames": ls, "file_frames": ld})
            continue
        if s["tris"] != d["tris"]:
            diffs.append({"object": n, "check": "tris", "source": s["tris"], "file": d["tris"]})
        if s["uv"] != d["uv"]:
            diffs.append({"object": n, "check": "uv", "source": s["uv"], "file": d["uv"]})
        if s["materials"] != d["materials"]:
            diffs.append({"object": n, "check": "materials", "source": s["materials"], "file": d["materials"]})
        size_err = max(abs(x - y) for x, y in zip(s["size"], d["size"]))
        if size_err > tol:
            diffs.append({"object": n, "check": "size", "source_m": [round(v, 4) for v in s["size"]],
                          "file_m": [round(v, 4) for v in d["size"]]})
        worst = (0.0, None)
        for fs, fd in zip(s["frames"], d["frames"]):
            err = max(max(abs(x - y) for x, y in zip(fs[k], fd[k])) for k in ("lo", "hi", "centre"))
            if err > worst[0]:
                worst = (err, fs["t"])
        if s["frames"] and not d["frames"]:
            diffs.append({"object": n, "check": "motion", "detail": "source moves, file has no animation for it"})
        elif worst[0] > tol:
            diffs.append({"object": n, "check": "motion", "worst_mm": round(worst[0] * 1000, 2),
                          "at_fraction_of_clip": worst[1]})
    report = {"format": a.format, "file": os.path.abspath(a.out), "bytes": os.path.getsize(a.out),
              "objects": names, "samples": a.samples, "differences": diffs, "pass": not diffs}
    print(json.dumps(report, indent=1))
    return 0 if not diffs else 1


if __name__ == "__main__":
    sys.exit(main())
