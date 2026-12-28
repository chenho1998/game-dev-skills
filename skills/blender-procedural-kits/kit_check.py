"""Check modular level pieces (walls, floors, corridors) so they snap together without gaps or
cracks. Prints JSON; exit 0 = all pieces fit, 1 = problems, 2 = bad input.

    python kit_check.py --blend kit.blend --grid 2.0 [--objects Wall_A Wall_B Floor_A] [--tol-mm 1]
    python kit_check.py --blend kit.blend --grid 2.0 --pair Wall_A Wall_B x    (does A's +X side match B's -X side?)

Per piece: size is a whole multiple of the grid on X and Y (height, and any side thinner than half
a grid such as a wall's depth, are free), origin sits on a grid
point, and open edges (holes) only lie on the outside faces of the piece's box, where the next
piece covers them. --pair compares the vertices on A's positive side with B's negative side along
the axis, in the plane of the seam: any vertex without a partner is a crack you will see in game.
"""
import argparse, json, os, sys
import bpy
import bmesh
from mathutils import Matrix, Vector


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--grid", type=float, required=True)
    p.add_argument("--objects", nargs="*"); p.add_argument("--tol-mm", type=float, default=1.0)
    p.add_argument("--pair", nargs=3, metavar=("A", "B", "AXIS"))
    return p.parse_args(argv)


def local_verts(ob):
    """Vertices relative to the piece's origin, scaled but not rotated (modifiers applied)."""
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    bm.transform(Matrix.Diagonal(ob.matrix_world.to_scale()).to_4x4())
    return bm


def near_multiple(v, g, tol):
    return abs(v / g - round(v / g)) * g <= tol


def piece_report(ob, grid, tol):
    bm = local_verts(ob)
    xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
    lo, hi = Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))
    issues = []
    size = hi - lo
    for axis, i in (("x", 0), ("y", 1)):
        if size[i] > grid / 2 and not near_multiple(size[i], grid, tol):  # thin sides (wall depth) are free
            issues.append(f"{axis} size {size[i]:.4f} m is not a multiple of {grid} m")
    o = ob.matrix_world.translation
    if not (near_multiple(o.x, grid, tol) and near_multiple(o.y, grid, tol)):
        issues.append(f"origin ({o.x:.4f}, {o.y:.4f}) is off the grid")
    inner_open = 0
    for e in bm.edges:
        if len(e.link_faces) == 1:
            mid = (e.verts[0].co + e.verts[1].co) / 2
            on_side = any(abs(mid[i] - lo[i]) <= tol or abs(mid[i] - hi[i]) <= tol for i in range(3))
            if not on_side:
                inner_open += 1
    if inner_open:
        issues.append(f"{inner_open} open edges inside the piece (a hole the next piece won't cover)")
    bm.free()
    return {"object": ob.name, "size_m": [round(v, 4) for v in size], "issues": issues}


def side_points(ob, axis, positive, tol):
    """World-space points on one side of the piece, projected into the seam plane."""
    i = "xyz".index(axis)
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); me = ev.to_mesh()
    pts = [ob.matrix_world @ v.co for v in me.vertices]; ev.to_mesh_clear()
    edge = max(p[i] for p in pts) if positive else min(p[i] for p in pts)
    keep = [p for p in pts if abs(p[i] - edge) <= tol]
    others = [j for j in range(3) if j != i]
    return edge, {(round(p[others[0]] / tol), round(p[others[1]] / tol)) for p in keep}


def main():
    a = cli()
    if not os.path.isfile(a.blend):
        print(json.dumps({"pass": False, "error": "no such file"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    tol = a.tol_mm / 1000
    names = a.objects or [o.name for o in bpy.data.objects if o.type == "MESH"]
    report = {"grid": a.grid, "pieces": [], "pairs": []}
    bad = 0
    for n in names:
        ob = bpy.data.objects.get(n)
        if not ob or ob.type != "MESH":
            print(json.dumps({"pass": False, "error": f"{n} is not a mesh"})); return 2
        r = piece_report(ob, a.grid, tol); report["pieces"].append(r); bad += bool(r["issues"])
    if a.pair:
        na, nb, axis = a.pair
        A, B = bpy.data.objects.get(na), bpy.data.objects.get(nb)
        if not A or not B or axis not in "xyz":
            print(json.dumps({"pass": False, "error": "--pair needs two mesh names and x, y or z"})); return 2
        ea, pa = side_points(A, axis, True, tol); eb, pb = side_points(B, axis, False, tol)
        # line B up against A: compare profiles only, wherever B currently sits
        only_a, only_b = len(pa - pb), len(pb - pa)
        pair = {"a": na, "b": nb, "axis": axis, "a_side_points": len(pa), "b_side_points": len(pb),
                "unmatched_a": only_a, "unmatched_b": only_b, "gap_m": round(eb - ea, 4)}
        report["pairs"].append(pair); bad += bool(only_a or only_b)
    report["pass"] = bad == 0
    print(json.dumps(report, indent=1))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
