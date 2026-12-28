"""Measure what a game asset costs and compare it with a platform budget.
Prints JSON; exit 0 = within budget (or no budget given), 1 = over budget, 2 = bad input.

    python asset_stats.py --blend prop.blend [--objects A B] [--budget web --kind prop]
    python asset_stats.py --blend hero.blend --budget mobile --kind character

Counts evaluated triangles (modifiers applied, as exported), material slots, an estimate of draw
calls (one per mesh per material used), unique image textures and their uncompressed memory with
mipmaps, and deform bones. Objects whose names start with LOD1+ suffixes (_LOD1, _LOD2...) or
collision prefixes (UCX_, col_, COL_) or end in -col/-colonly are reported but not counted in the
render total.
"""
import argparse, json, os, re, sys
import bpy

# Planning ballparks written for this repo. Tune per game; real cost also depends on
# screen size, overdraw, shaders and how many copies are visible.
BUDGETS = {
    #           prop tris  character tris  materials  texture side
    "mobile":  {"prop": 2000,  "character": 10000, "materials": 2, "texture": 1024},
    "web":     {"prop": 6000,  "character": 25000, "materials": 3, "texture": 2048},
    "desktop": {"prop": 25000, "character": 70000, "materials": 5, "texture": 4096},
}
LOD_RE = re.compile(r"_LOD[1-9]\d*$", re.I)
COL_RE = re.compile(r"^(UCX_|UBX_|USP_|UCP_|col_)|(-col|-colonly)$", re.I)


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend"); p.add_argument("--import", dest="imp", help="a .glb/.gltf/.fbx to load instead")
    p.add_argument("--objects", nargs="*")
    p.add_argument("--budget", choices=sorted(BUDGETS)); p.add_argument("--kind", choices=["prop", "character"], default="prop")
    return p.parse_args(argv)


def load(a):
    if a.blend:
        bpy.ops.wm.open_mainfile(filepath=a.blend)
    elif a.imp:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ext = os.path.splitext(a.imp)[1].lower()
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=a.imp)
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=a.imp)
        else:
            raise SystemExit(2)


def role(name):
    if COL_RE.search(name):
        return "collision"
    if LOD_RE.search(name):
        return "lod"
    return "render"


def mesh_stats(ob, dg):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        me.calc_loop_triangles()
        tris = len(me.loop_triangles)
        used = {p.material_index for p in me.polygons}
    finally:
        ev.to_mesh_clear()
    slots = [ob.material_slots[i].material for i in used if i < len(ob.material_slots)]
    return tris, max(1, len(used)), [m for m in slots if m]


def images_of(mat):
    out = set()
    if mat and mat.node_tree:
        for n in mat.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                out.add(n.image)
    return out


def main():
    a = cli()
    try:
        load(a)
    except (RuntimeError, SystemExit) as e:
        print(json.dumps({"pass": False, "error": f"could not load: {e}"})); return 2
    dg = bpy.context.evaluated_depsgraph_get()
    if a.objects:
        missing = [n for n in a.objects if n not in bpy.data.objects]
        if missing:
            print(json.dumps({"pass": False, "error": f"missing objects: {missing}"})); return 2
        obs = [bpy.data.objects[n] for n in a.objects]
    else:
        obs = list(bpy.data.objects)

    rows, total, draws, mats, imgs, bones = [], 0, 0, set(), set(), 0
    for ob in obs:
        if ob.type == "ARMATURE":
            bones += sum(1 for b in ob.data.bones if b.use_deform)
            continue
        if ob.type != "MESH":
            continue
        tris, n_used, slot_mats = mesh_stats(ob, dg)
        r = role(ob.name)
        rows.append({"object": ob.name, "role": r, "tris": tris, "materials_used": n_used})
        if r == "render":
            total += tris; draws += n_used
            mats.update(m.name for m in slot_mats)
            for m in slot_mats:
                imgs |= images_of(m)

    tex = []
    vram = 0.0
    for im in imgs:
        w, h = im.size
        mb = w * h * 4 * 4 / 3 / (1024 * 1024)  # RGBA8 plus a full mip chain
        vram += mb
        tex.append({"image": im.name, "size": [w, h], "mb_uncompressed": round(mb, 2)})

    report = {"objects": rows, "render_tris": total, "draw_calls_est": draws,
              "materials": sorted(mats), "textures": tex, "texture_mb_uncompressed": round(vram, 2),
              "deform_bones": bones}
    over = []
    if a.budget:
        b = BUDGETS[a.budget]
        if total > b[a.kind]:
            over.append(f"triangles {total} > {b[a.kind]} ({a.budget} {a.kind})")
        if len(mats) > b["materials"]:
            over.append(f"materials {len(mats)} > {b['materials']}")
        for t in tex:
            if max(t["size"]) > b["texture"]:
                over.append(f"texture {t['image']} {t['size'][0]}x{t['size'][1]} > {b['texture']}")
        report["budget"] = {"preset": a.budget, "kind": a.kind, **b, "over": over}
    report["pass"] = not over
    print(json.dumps(report, indent=1))
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
