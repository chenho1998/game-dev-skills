"""Make LOD copies of static meshes by decimation and report their triangle counts.

    python make_lods.py --blend prop.blend --objects Crate [--ratios 0.5 0.25 0.1] [--mode collapse|planar] [--out prop_lods.blend]

Each object gets copies named <name>_LOD1, _LOD2 ... (the source keeps its name and is LOD0).
Copies use the evaluated mesh (modifiers applied), so they are static snapshots: skinned characters
need a separate workflow that keeps vertex groups and the armature. `collapse` suits organic shapes
and scans; `planar` merges flat areas (good for hard-surface props) and uses an angle limit
(--angle, degrees). Existing copies with the same names are replaced. Always saves to --out (never
overwrites the input); default <input>_lods.blend. Exit 2 on bad input.
"""
import argparse, json, math, os, sys
import bpy


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--objects", nargs="+", required=True)
    p.add_argument("--ratios", nargs="+", type=float, default=[0.5, 0.25, 0.1])
    p.add_argument("--mode", choices=["collapse", "planar"], default="collapse")
    p.add_argument("--angle", type=float, default=5.0)
    p.add_argument("--out")
    return p.parse_args(argv)


def tri_count(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); n = len(me.loop_triangles); ev.to_mesh_clear()
    return n


def main():
    a = cli()
    if not os.path.isfile(a.blend):
        print(json.dumps({"pass": False, "error": "no such file"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    out = a.out or os.path.splitext(a.blend)[0] + "_lods.blend"
    if os.path.abspath(out) == os.path.abspath(a.blend):
        print(json.dumps({"pass": False, "error": "--out must differ from the input"})); return 2
    result = []
    for name in a.objects:
        src = bpy.data.objects.get(name)
        if not src or src.type != "MESH":
            print(json.dumps({"pass": False, "error": f"{name} is not a mesh object"})); return 2
        dg = bpy.context.evaluated_depsgraph_get()
        base_tris = tri_count(src)
        levels = [{"name": name, "ratio": 1.0, "tris": base_tris}]
        for i, ratio in enumerate(a.ratios, start=1):
            lod_name = f"{name}_LOD{i}"
            old = bpy.data.objects.get(lod_name)
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            me = bpy.data.meshes.new_from_object(src.evaluated_get(dg))
            me.name = lod_name
            lod = bpy.data.objects.new(lod_name, me)
            lod.matrix_world = src.matrix_world.copy()
            for coll in src.users_collection:
                coll.objects.link(lod)
            mod = lod.modifiers.new("decimate", "DECIMATE")
            if a.mode == "collapse":
                mod.decimate_type = "COLLAPSE"; mod.ratio = ratio
            else:
                mod.decimate_type = "DISSOLVE"; mod.angle_limit = math.radians(a.angle * i)
            with bpy.context.temp_override(object=lod, active_object=lod, selected_objects=[lod]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
            lod.hide_render = True
            levels.append({"name": lod_name, "ratio": ratio, "tris": tri_count(lod)})
        result.append({"object": name, "levels": levels})
    bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
    print(json.dumps({"pass": True, "saved": out, "lods": result}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
