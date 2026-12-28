"""Health check for game meshes. Prints JSON with errors and warnings; exit 0 = no errors,
1 = errors found, 2 = bad input.

    python asset_qa.py --blend prop.blend [--objects A B] [--max-influences 4] [--shots out/]

Errors (fix before export):
  open_edges        edges with one face: holes, or a cap missing (ignored with --allow-open)
  nonmanifold       edges shared by 3+ faces
  flipped_faces     faces whose winding disagrees with their neighbours (black patches in engines)
  zfight            faces lying on top of other faces, in the same or another object
  no_uv             mesh has no UV map (textures and normal maps can't work)
  unweighted        skinned mesh vertices that no bone moves
  too_many_bones    vertices with more bone influences than --max-influences
Warnings:
  degenerate        faces with (almost) zero area
  loose             vertices or edges not part of any face
  uv_degenerate     faces whose UVs collapse to (almost) zero area
  uv_outside        UVs outside 0..1 (fine for tiling, wrong for an atlas)
  weights_not_1     vertex weights that don't add up to 1
  missing_texture   image nodes with no image, or an image file that isn't there
  islands           number of separate pieces (info: a "single" prop in 12 pieces is a clue)
--shots renders four small Cycles views (front, side, back, 3/4 top) into the folder to look at.
"""
import argparse, json, math, os, sys
from collections import defaultdict
import bpy
import bmesh  # after bpy: the bpy package only provides bmesh once bpy is loaded
from mathutils import Vector


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend"); p.add_argument("--objects", nargs="*")
    p.add_argument("--max-influences", type=int, default=4)
    p.add_argument("--allow-open", action="store_true", help="planes, cards and decals are open on purpose")
    p.add_argument("--shots", help="folder for four preview renders")
    return p.parse_args(argv)


def evaluated_bmesh(ob, dg):
    """World-space bmesh of the object as it will export (modifiers applied, armature at rest)."""
    arm = [m for m in ob.modifiers if m.type == "ARMATURE" and m.show_viewport]
    for m in arm:
        m.show_viewport = False
    dg.update()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); ev.to_mesh_clear()
    for m in arm:
        m.show_viewport = True
    bm.transform(ob.matrix_world)
    bm.normal_update()
    return bm


def face_key(f, step=1e-4):
    c = f.calc_center_median()
    return (round(c.x / step), round(c.y / step), round(c.z / step))


def check_mesh(ob, dg, a, zmap, out):
    bm = evaluated_bmesh(ob, dg)
    err, warn = out["errors"], out["warnings"]
    name = ob.name
    opened = [e for e in bm.edges if len(e.link_faces) == 1]
    nonman = [e for e in bm.edges if len(e.link_faces) > 2]
    if opened and not a.allow_open:
        err.append({"object": name, "check": "open_edges", "count": len(opened)})
    if nonman:
        err.append({"object": name, "check": "nonmanifold", "count": len(nonman)})

    # winding: an edge between two faces should be walked in opposite directions by them
    flipped = 0
    for e in bm.edges:
        if len(e.link_faces) == 2:
            f1, f2 = e.link_faces
            def dir_in(f):
                vs = list(f.verts)
                i = vs.index(e.verts[0]); j = vs.index(e.verts[1])
                return 1 if (j - i) % len(vs) == 1 else -1
            if dir_in(f1) == dir_in(f2):
                flipped += 1
    if flipped:
        err.append({"object": name, "check": "flipped_faces", "count": flipped, "detail": "edges where neighbouring faces disagree; recalculate normals"})

    degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    if degenerate:
        warn.append({"object": name, "check": "degenerate", "count": degenerate})
    loose_v = sum(1 for v in bm.verts if not v.link_faces)
    loose_e = sum(1 for e in bm.edges if not e.link_faces)
    if loose_v or loose_e:
        warn.append({"object": name, "check": "loose", "verts": loose_v, "edges": loose_e})

    # pieces
    seen, islands = set(), 0
    for f in bm.faces:
        if f.index in seen:
            continue
        islands += 1
        stack = [f]
        while stack:
            g = stack.pop()
            if g.index in seen:
                continue
            seen.add(g.index)
            for e in g.edges:
                stack.extend(h for h in e.link_faces if h.index not in seen)
    out["info"].append({"object": name, "faces": len(bm.faces), "islands": islands})

    # coincident faces (z-fighting): same centre and parallel normal
    for f in bm.faces:
        if f.calc_area() < 1e-10:
            continue
        zmap[face_key(f)].append((name, f.normal.copy(), f.calc_area()))

    me = ob.data
    if not me.uv_layers:
        err.append({"object": name, "check": "no_uv"})
    else:
        uv = bm.loops.layers.uv.active
        outside = uv_bad = 0
        for f in bm.faces:
            pts = [l[uv].uv for l in f.loops]
            if any(p.x < -1e-4 or p.x > 1.0001 or p.y < -1e-4 or p.y > 1.0001 for p in pts):
                outside += 1
            area = 0.0
            for i in range(1, len(pts) - 1):
                area += abs((pts[i] - pts[0]).cross(pts[i + 1] - pts[0])) / 2
            if area < 1e-9 and f.calc_area() > 1e-8:
                uv_bad += 1
        if uv_bad:
            warn.append({"object": name, "check": "uv_degenerate", "count": uv_bad})
        if outside:
            warn.append({"object": name, "check": "uv_outside", "count": outside})

    skinned = any(m.type == "ARMATURE" for m in ob.modifiers) or ob.parent_type == "ARMATURE"
    if skinned:
        arm = ob.find_armature()
        deform = {b.name for b in arm.data.bones if b.use_deform} if arm else set()
        idx = {g.index: g.name for g in ob.vertex_groups if g.name in deform}
        unweighted = too_many = not_one = 0
        for v in me.vertices:
            ws = [g.weight for g in v.groups if g.group in idx and g.weight > 1e-4]
            if not ws:
                unweighted += 1
            if len(ws) > a.max_influences:
                too_many += 1
            if ws and abs(sum(ws) - 1) > 0.01:
                not_one += 1
        if unweighted:
            err.append({"object": name, "check": "unweighted", "count": unweighted})
        if too_many:
            err.append({"object": name, "check": "too_many_bones", "count": too_many, "max": a.max_influences})
        if not_one:
            warn.append({"object": name, "check": "weights_not_1", "count": not_one})

    for slot in ob.material_slots:
        mat = slot.material
        if not mat or not mat.node_tree:
            continue
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                if not n.image:
                    warn.append({"object": name, "check": "missing_texture", "detail": f"{mat.name}: empty image node"})
                elif n.image.source == "FILE" and not n.image.packed_file and not os.path.isfile(bpy.path.abspath(n.image.filepath)):
                    warn.append({"object": name, "check": "missing_texture", "detail": f"{mat.name}: {n.image.filepath}"})
    bm.free()


def zfight_report(zmap, out):
    hits = defaultdict(int)
    for key, faces in zmap.items():
        if len(faces) < 2:
            continue
        for i in range(len(faces)):
            for j in range(i + 1, len(faces)):
                (na, va, aa), (nb, vb, ab) = faces[i], faces[j]
                if abs(va.dot(vb)) > 0.999 and min(aa, ab) / max(aa, ab) > 0.2:
                    hits[tuple(sorted((na, nb)))] += 1
    for (na, nb), n in sorted(hits.items()):
        out["errors"].append({"object": na if na == nb else f"{na} + {nb}", "check": "zfight", "count": n})


def shots(obs, folder):
    os.makedirs(folder, exist_ok=True)
    sc = bpy.context.scene
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centre, radius = (lo + hi) / 2, max((hi - lo).length / 2, 0.01)
    cam_data = bpy.data.cameras.new("qa_cam"); cam = bpy.data.objects.new("qa_cam", cam_data)
    sc.collection.objects.link(cam); sc.camera = cam
    sun = bpy.data.objects.new("qa_sun", bpy.data.lights.new("qa_sun", "SUN")); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    if sc.world is None:
        sc.world = bpy.data.worlds.new("qa_world")
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y = 480, 360
    files = []
    views = {"front": (0, -1, 0.15), "side": (1, 0, 0.15), "back": (0, 1, 0.15), "top34": (0.7, -0.7, 0.8)}
    for label, d in views.items():
        direction = Vector(d).normalized()
        cam.location = centre + direction * radius * 3.2
        cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(os.path.abspath(folder), f"{label}.png")
        bpy.ops.render.render(write_still=True)
        files.append(sc.render.filepath)
    for o in (cam, sun):
        bpy.data.objects.remove(o, do_unlink=True)
    return files


def main():
    a = cli()
    if a.blend:
        if not os.path.isfile(a.blend):
            print(json.dumps({"pass": False, "error": "no such file"})); return 2
        bpy.ops.wm.open_mainfile(filepath=a.blend)
    names = a.objects or [o.name for o in bpy.data.objects if o.type == "MESH"]
    obs = []
    for n in names:
        ob = bpy.data.objects.get(n)
        if not ob or ob.type != "MESH":
            print(json.dumps({"pass": False, "error": f"{n} is not a mesh object"})); return 2
        obs.append(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    out = {"errors": [], "warnings": [], "info": []}
    zmap = defaultdict(list)
    for ob in obs:
        check_mesh(ob, dg, a, zmap, out)
    zfight_report(zmap, out)
    if a.shots and obs:
        out["shots"] = shots(obs, a.shots)
    out["pass"] = not out["errors"]
    print(json.dumps(out, indent=1))
    return 0 if out["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
