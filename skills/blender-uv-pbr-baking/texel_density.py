"""Report texel density (texture pixels per metre of surface) per mesh, so props that sit next to
each other get the same sharpness. Prints JSON; exit 1 if any object is outside --target ± --tol %.

    python texel_density.py --blend level.blend [--objects A B] --texture 1024 [--target 512 --tol 25]

Density = texture size × sqrt(UV area / world surface area). Common targets: ~256 px/m for mobile
props seen from a distance, ~512 px/m for web third-person games, 1024 px/m for close-up desktop
props; pick one per game and keep it. Also reports UV coverage (share of the 0..1 square used).
"""
import argparse, json, math, sys
import bpy
import bmesh


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend"); p.add_argument("--objects", nargs="*")
    p.add_argument("--texture", type=int, required=True); p.add_argument("--target", type=float); p.add_argument("--tol", type=float, default=25.0)
    return p.parse_args(argv)


def main():
    a = cli()
    if a.blend:
        bpy.ops.wm.open_mainfile(filepath=a.blend)
    names = a.objects or [o.name for o in bpy.data.objects if o.type == "MESH"]
    rows, bad = [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for n in names:
        ob = bpy.data.objects.get(n)
        if not ob or ob.type != "MESH":
            print(json.dumps({"pass": False, "error": f"{n} is not a mesh"})); return 2
        ev = ob.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear(); bm.transform(ob.matrix_world)
        uv = bm.loops.layers.uv.active
        if uv is None:
            rows.append({"object": n, "error": "no UV map"}); bad.append(n); bm.free(); continue
        world = uvarea = 0.0
        for f in bm.faces:
            world += f.calc_area()
            pts = [l[uv].uv for l in f.loops]
            uvarea += abs(sum((pts[i].x * pts[(i + 1) % len(pts)].y - pts[(i + 1) % len(pts)].x * pts[i].y) for i in range(len(pts)))) / 2
        bm.free()
        dens = a.texture * math.sqrt(uvarea / world) if world > 0 else 0.0
        row = {"object": n, "px_per_m": round(dens, 1), "uv_coverage_pct": round(min(uvarea, 1.0) * 100, 1), "surface_m2": round(world, 4)}
        if a.target and abs(dens - a.target) > a.target * a.tol / 100:
            row["off_target"] = True; bad.append(n)
        rows.append(row)
    print(json.dumps({"texture": a.texture, "target": a.target, "objects": rows, "pass": not bad}, indent=1))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
