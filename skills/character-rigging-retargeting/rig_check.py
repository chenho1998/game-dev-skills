"""Rig QA check for game characters (Blender 4.x / 5.x).

Usage (Blender installed):
    blender -b character.blend --python rig_check.py -- --out rig_report.md --glb character.glb
    blender -b --python rig_check.py -- --input character.glb --out rig_report.md
Usage (pip install bpy, Python 3.11):
    python rig_check.py --input character.fbx --out rig_report.md

Options:
    --input PATH      .blend, .glb/.gltf or .fbx to load (default: the open file)
    --armature NAME   armature object to check (default: the one with most bones)
    --out PATH        markdown report (default: rig_report.md)
    --glb PATH        export a GLB and re-import it to confirm the skin survives
    --max-influences N  per-vertex bone limit (default 4, the glTF/three.js default)
    --no-bend         skip the 45/90/120 degree bend test

Exit code 1 when any check FAILs, so it can run in CI.
Read-only on your .blend: it never saves. Poses are reset after the bend test.
"""
import argparse
import math
import os
import re
import sys

import bpy
from mathutils import Vector

# ---------------------------------------------------------------- helpers
SIDE_PATTERNS = [
    (re.compile(r"(?i)(^|[._\- ])l$|[._\-]l[._\-]|left"), "L"),
    (re.compile(r"(?i)(^|[._\- ])r$|[._\-]r[._\-]|right"), "R"),
]
JOINTS = {
    "shoulder": re.compile(r"(?i)upper_?arm|upperarm|arm_?upper|^arm[._\-]|shoulder"),
    "elbow": re.compile(r"(?i)fore_?arm|lower_?arm|lowerarm|elbow"),
    "knee": re.compile(r"(?i)shin|calf|lower_?leg|lowerleg|knee"),
}
HUMANOID = {
    "hips": r"hip|pelvis",
    "spine": r"spine",
    "head": r"head",
    "upper arm": r"upper_?arm|^arm",
    "forearm": r"fore_?arm|lower_?arm",
    "hand": r"hand|wrist",
    "thigh": r"thigh|upper_?leg|upleg",
    "shin": r"shin|calf|lower_?leg|^leg",
    "foot": r"foot|ankle",
}


def side_of(name):
    for pat, side in SIDE_PATTERNS:
        if pat.search(name):
            return side
    return None


def mirror_name(name):
    swaps = [(".L", ".R"), ("_L", "_R"), ("-L", "-R"), (".l", ".r"), ("_l", "_r"),
             ("Left", "Right"), ("left", "right"), ("LEFT", "RIGHT")]
    for a, b in swaps:
        if a in name:
            return name.replace(a, b)
        if b in name:
            return name.replace(b, a)
    return None


class Report:
    def __init__(self):
        self.rows = []

    def add(self, status, check, detail):
        self.rows.append((status, check, detail))

    @property
    def failed(self):
        return any(r[0] == "FAIL" for r in self.rows)

    def markdown(self, title):
        counts = {s: sum(1 for r in self.rows if r[0] == s) for s in ("PASS", "WARN", "FAIL")}
        out = [f"# Rig QA report: {title}", "",
               f"Result: **{'FAIL' if self.failed else 'PASS'}** "
               f"({counts['PASS']} pass, {counts['WARN']} warn, {counts['FAIL']} fail)", "",
               "| Status | Check | Detail |", "|---|---|---|"]
        for s, c, d in self.rows:
            out.append(f"| {s} | {c} | {d.replace('|', '/')} |")
        return "\n".join(out) + "\n"


def load_input(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    else:
        raise SystemExit(f"Unsupported input: {path}")


def skinned_meshes(arm):
    out = []
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if any(m.type == "ARMATURE" and m.object == arm for m in ob.modifiers):
            out.append(ob)
    return out


def dist_point_segment(p, a, b):
    ab = b - a
    t = 0.0 if ab.length_squared == 0 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length


# ---------------------------------------------------------------- checks
def check_hierarchy(arm, rep):
    bones = arm.data.bones
    roots = [b.name for b in bones if b.parent is None]
    if len(roots) == 1:
        rep.add("PASS", "Single root bone", roots[0])
    else:
        rep.add("FAIL", "Single root bone", f"{len(roots)} roots: {', '.join(roots[:8])}. Parent them under one root/hips bone.")

    missing = []
    for label, pat in HUMANOID.items():
        if not any(re.search(pat, b.name, re.I) for b in bones):
            missing.append(label)
    if not missing:
        rep.add("PASS", "Humanoid bones found", "hips, spine, head, arms, hands, legs, feet")
    else:
        rep.add("WARN", "Humanoid bones found", f"not found by name: {', '.join(missing)} (fine for non-humanoids; rename for auto-mapping)")

    unpaired = []
    for b in bones:
        if side_of(b.name):
            m = mirror_name(b.name)
            if m and m not in bones:
                unpaired.append(b.name)
    if unpaired:
        rep.add("WARN", "Left/right naming pairs", f"no mirror bone for: {', '.join(unpaired[:10])}")
    else:
        rep.add("PASS", "Left/right naming pairs", "every sided bone has a mirror")

    bad = [b.name for b in bones if re.search(r"\.\d{3}$", b.name) or " " in b.name]
    if bad:
        rep.add("WARN", "Clean bone names", f"auto-suffixes or spaces: {', '.join(bad[:10])}")
    else:
        rep.add("PASS", "Clean bone names", "no .001 suffixes or spaces")


def check_transforms(arm, rep):
    s, r = arm.scale, arm.rotation_euler
    if any(abs(v - 1) > 1e-4 for v in s) or any(abs(v) > 1e-4 for v in r):
        rep.add("WARN", "Armature transform applied", f"scale {tuple(round(v,3) for v in s)}, rotation {tuple(round(math.degrees(v),1) for v in r)}. Apply (Ctrl+A) before export or retarget.")
    else:
        rep.add("PASS", "Armature transform applied", "scale 1, rotation 0")


def check_rest_pose(arm, rep):
    """T-pose vs A-pose from the upper arm angle to horizontal."""
    mw = arm.matrix_world
    angles = []
    for b in arm.data.bones:
        if JOINTS["shoulder"].search(b.name) and side_of(b.name) and "shoulder" not in b.name.lower():
            v = (mw @ b.tail_local) - (mw @ b.head_local)
            horiz = math.hypot(v.x, v.y)
            angles.append(math.degrees(math.atan2(-v.z, horiz)))
    if not angles:
        rep.add("WARN", "Rest pose", "upper arm bones not found by name; check T/A-pose by eye")
        return
    a = sum(angles) / len(angles)
    pose = "T-pose" if abs(a) < 15 else ("A-pose" if a < 60 else "arms down")
    rep.add("PASS" if pose == "T-pose" else "WARN", "Rest pose",
            f"arms {a:.0f} deg below horizontal ({pose}). Source and target must share the rest pose; Godot's humanoid profile and Mixamo expect T-pose.")


def check_weights(arm, meshes, rep, max_inf):
    deform = {b.name for b in arm.data.bones if b.use_deform}
    used = set()
    for ob in meshes:
        idx_to_name = {vg.index: vg.name for vg in ob.vertex_groups}
        stray_groups = [vg.name for vg in ob.vertex_groups if vg.name not in arm.data.bones]
        unweighted = unnormalised = over = 0
        for v in ob.data.vertices:
            ws = [(idx_to_name[g.group], g.weight) for g in v.groups
                  if idx_to_name.get(g.group) in deform and g.weight > 1e-6]
            for n, _ in ws:
                used.add(n)
            total = sum(w for _, w in ws)
            if total <= 1e-6:
                unweighted += 1
            elif abs(total - 1) > 0.01:
                unnormalised += 1
            if len(ws) > max_inf:
                over += 1
        n = len(ob.data.vertices)
        rep.add("FAIL" if unweighted else "PASS", f"Unweighted vertices ({ob.name})",
                f"{unweighted} of {n} have no deform weight" + (" (they stay frozen in place)" if unweighted else ""))
        rep.add("WARN" if unnormalised else "PASS", f"Weights sum to 1 ({ob.name})",
                f"{unnormalised} vertices off by more than 0.01" + (". Blender and the glTF exporter normalise silently, but other engines may not: Weights > Normalize All." if unnormalised else ""))
        rep.add("WARN" if over else "PASS", f"Max {max_inf} influences ({ob.name})",
                f"{over} vertices exceed {max_inf}" + (". Weights > Limit Total, then Normalize All." if over else ""))
        if stray_groups:
            rep.add("WARN", f"Vertex groups without a bone ({ob.name})", ", ".join(stray_groups[:10]))
    unused = sorted(deform - used)
    if unused:
        rep.add("WARN", "Deform bones with no weights", f"{', '.join(unused[:12])}. Untick Deform if they are helpers.")


def check_stray_influence(arm, meshes, rep):
    mw = arm.matrix_world
    seg = {b.name: (mw @ b.head_local, mw @ b.tail_local, b.length) for b in arm.data.bones}
    for ob in meshes:
        corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        diag = (max(corners, key=lambda c: c.length) - min(corners, key=lambda c: c.length)).length or 1.0
        idx_to_name = {vg.index: vg.name for vg in ob.vertex_groups}
        far = {}
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            for g in v.groups:
                name = idx_to_name.get(g.group)
                if name not in seg or g.weight < 0.05:
                    continue
                a, b, length = seg[name]
                if dist_point_segment(p, a, b) > max(2.5 * length, 0.25 * diag):
                    far[name] = far.get(name, 0) + 1
        if far:
            worst = sorted(far.items(), key=lambda kv: -kv[1])[:6]
            rep.add("WARN", f"Stray bone influence ({ob.name})",
                    "far-away vertices weighted to: " + ", ".join(f"{n} ({c})" for n, c in worst))
        else:
            rep.add("PASS", f"Stray bone influence ({ob.name})", "no bone pulls far-away vertices")


def mesh_state(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    areas = [p.area for p in me.polygons]
    edges = [(me.vertices[e.vertices[0]].co - me.vertices[e.vertices[1]].co).length for e in me.edges]
    ev.to_mesh_clear()
    return areas, edges


def check_bends(arm, meshes, rep):
    if not meshes:
        return
    targets = []
    for b in arm.data.bones:
        for joint, pat in JOINTS.items():
            if pat.search(b.name) and b.use_deform:
                targets.append((joint, b.name))
                break
    if not targets:
        rep.add("WARN", "Bend test", "no shoulder/elbow/knee bones found by name")
        return
    prev_pos = arm.data.pose_position
    arm.data.pose_position = "POSE"
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    rest = {ob.name: mesh_state(ob) for ob in meshes}
    for joint, name in targets:
        pb = arm.pose.bones[name]
        results = []
        for deg in (45, 90, 120):
            best = None
            for sign in (1, -1):  # one direction is the natural bend; keep the cleaner one
                pb.rotation_euler = (math.radians(deg) * sign, 0, 0)
                bpy.context.view_layer.update()
                collapsed = stretched = 0
                for ob in meshes:
                    ra, re_ = rest[ob.name]
                    pa, pe = mesh_state(ob)
                    collapsed += sum(1 for r, p in zip(ra, pa) if r > 1e-9 and p / r < 0.2)
                    stretched += sum(1 for r, p in zip(re_, pe) if r > 1e-9 and p / r > 2.5)
                score = collapsed + stretched
                if best is None or score < best[0]:
                    best = (score, collapsed, stretched)
            results.append((deg, best[1], best[2]))
        pb.rotation_euler = (0, 0, 0)
        bpy.context.view_layer.update()
        total_faces = sum(len(rest[ob.name][0]) for ob in meshes) or 1
        detail = "; ".join(f"{d} deg: {c} collapsed faces, {s} stretched edges" for d, c, s in results)
        # FAIL: over 1% of faces break at a normal bend (45/90). WARN: anything breaks.
        severe = any(d <= 90 and (c + s) / total_faces > 0.01 for d, c, s in results)
        status = "FAIL" if severe else ("WARN" if any(c + s for _, c, s in results) else "PASS")
        rep.add(status, f"Bend {joint} ({name})", detail)
    arm.data.pose_position = prev_pos
    bpy.context.view_layer.update()


def check_export(arm, path, rep):
    try:
        bpy.ops.object.select_all(action="DESELECT")
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB")
    except Exception as e:  # noqa: BLE001
        rep.add("FAIL", "GLB export", f"export failed: {e}")
        return
    n_bones = len(arm.data.bones)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    skinned = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
    if arms and skinned:
        got = max(len(a.data.bones) for a in arms)
        rep.add("PASS", "GLB export and re-import",
                f"{os.path.basename(path)} ({os.path.getsize(path)//1024} KB): {got} bones (source {n_bones}), {len(skinned)} skinned mesh(es)")
    else:
        rep.add("FAIL", "GLB export and re-import", "re-imported file has no armature or no skinned mesh")


# ---------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--input")
    ap.add_argument("--armature")
    ap.add_argument("--out", default="rig_report.md")
    ap.add_argument("--glb")
    ap.add_argument("--max-influences", type=int, default=4)
    ap.add_argument("--no-bend", action="store_true")
    a = ap.parse_args(argv)

    if a.input:
        load_input(os.path.abspath(a.input))
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    if a.armature:
        arms = [o for o in arms if o.name == a.armature]
    if not arms:
        raise SystemExit("No armature found.")
    arm = max(arms, key=lambda o: len(o.data.bones))
    meshes = skinned_meshes(arm)

    rep = Report()
    rep.add("PASS" if meshes else "FAIL", "Skinned meshes",
            ", ".join(m.name for m in meshes) or "no mesh has an Armature modifier pointing at this armature")
    check_hierarchy(arm, rep)
    check_transforms(arm, rep)
    check_rest_pose(arm, rep)
    check_weights(arm, meshes, rep, a.max_influences)
    check_stray_influence(arm, meshes, rep)
    if not a.no_bend:
        check_bends(arm, meshes, rep)
    if a.glb:
        check_export(arm, os.path.abspath(a.glb), rep)

    title = a.input or bpy.data.filepath or arm.name
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(rep.markdown(os.path.basename(title)))
    print(rep.markdown(os.path.basename(title)))
    if rep.failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
