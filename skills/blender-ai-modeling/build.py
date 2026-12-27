"""Build a model from parts.json with Blender's Python (bpy), in stages.

    python build.py parts.json grey   out/      # proportions only, one grey material
    python build.py parts.json bevel  out/      # same shapes, rounded edges
    python build.py parts.json final  out/      # materials from the "color" field
Options: --render (PNG of the front 3/4 view, Cycles CPU, small)  --glb (game export)

parts.json: {"name": {"shape": "box"|"cylinder", "size": [x, y, z], "at": [x, y, z],
             "on": "other_part"|null, "color": "orange", "bevel": 0.6, "rot": [rx, ry, rz]}}
Units are centimetres; X width, Y depth (front is negative), Z up, ground Z = 0.
"at" is the part's centre. Cylinders: size = [diameter_x, diameter_y, length], axis = Z
unless rot turns it. Writes <out>/<stage>.blend (never overwrites an input file).
"""
import json, math, os, sys
import bpy

CM = 0.01
PALETTE = {  # base colour (linear RGB), roughness, metallic
    "grey": ((0.5, 0.5, 0.5), 0.6, 0.0), "black": ((0.02, 0.02, 0.02), 0.45, 0.0),
    "white": ((0.8, 0.8, 0.8), 0.5, 0.0), "cream": ((0.8, 0.7, 0.5), 0.5, 0.0),
    "orange": ((0.8, 0.22, 0.03), 0.4, 0.0), "red": ((0.6, 0.03, 0.03), 0.4, 0.0),
    "blue": ((0.03, 0.12, 0.5), 0.4, 0.0), "green": ((0.05, 0.3, 0.06), 0.5, 0.0),
    "wood": ((0.35, 0.18, 0.07), 0.7, 0.0), "chrome": ((0.9, 0.9, 0.9), 0.12, 1.0),
    "gold": ((0.9, 0.6, 0.2), 0.25, 1.0), "rubber": ((0.03, 0.03, 0.03), 0.85, 0.0),
}


def material(name, stage):
    key = "grey" if stage == "grey" else name
    m = bpy.data.materials.get(key) or bpy.data.materials.new(key)
    col, rough, metal = PALETTE.get(key, PALETTE["grey"])
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*col, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    return m


def build(parts, stage):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, p in parts.items():
        sx, sy, sz = (v * CM for v in p["size"])
        loc = tuple(v * CM for v in p["at"])
        if p["shape"] == "box":
            bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
            ob = bpy.context.object
            ob.scale = (sx, sy, sz)
        elif p["shape"] == "cylinder":
            bpy.ops.mesh.primitive_cylinder_add(vertices=p.get("segments", 32), radius=0.5, depth=1, location=loc)
            ob = bpy.context.object
            ob.scale = (sx, sy, sz)
        else:
            raise SystemExit(f"{name}: unknown shape {p['shape']}")
        ob.rotation_euler = tuple(math.radians(a) for a in p.get("rot", (0, 0, 0)))
        ob.name = ob.data.name = name
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        if stage in ("bevel", "final"):
            mod = ob.modifiers.new("bevel", "BEVEL")
            mod.width = p.get("bevel", 0.4) * CM
            mod.segments = 3
            mod.limit_method = "ANGLE"
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, "shade_auto_smooth") else None
        ob.data.materials.append(material(p.get("color", "grey"), stage))


def stats():
    dg = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            me = ob.evaluated_get(dg).to_mesh()
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            ob.evaluated_get(dg).to_mesh_clear()
    return tris


def render(path):
    import mathutils
    obs = [o for o in bpy.data.objects if o.type == "MESH"]
    pts = [o.matrix_world @ mathutils.Vector(c) for o in obs for c in o.bound_box]
    lo = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
    hi = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
    centre, size = (lo + hi) / 2, (hi - lo).length
    bpy.ops.object.camera_add(location=centre + mathutils.Vector((0.6, -1.4, 0.7)) * size)
    cam = bpy.context.object
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    for loc, energy, col in (((-1, -1, 1.5), 60, (1, 0.95, 0.9)), ((1.5, -0.5, 0.5), 12, (0.8, 0.9, 1)), ((0, 1.5, 1), 25, (1, 1, 1))):
        bpy.ops.object.light_add(type="AREA", location=centre + mathutils.Vector(loc) * size)
        lt = bpy.context.object
        lt.data.energy, lt.data.color, lt.data.size = energy * size * size, col, size
        lt.rotation_euler = (centre - lt.location).to_track_quat("-Z", "Y").to_euler()
    sc = bpy.context.scene
    sc.world = sc.world or bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.06, 1)  # metals need something to reflect
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    flags = {a for a in args if a.startswith("--")}
    pos = [a for a in args if not a.startswith("--")]
    if len(pos) != 3 or pos[1] not in ("grey", "bevel", "final"):
        raise SystemExit(__doc__)
    parts_path, stage, out = pos
    parts = json.load(open(parts_path))
    os.makedirs(out, exist_ok=True)
    build(parts, stage)
    blend = os.path.abspath(os.path.join(out, f"{stage}.blend"))
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    print(f"PARTS {len(parts)} TRIANGLES {stats()} SAVED {blend}")
    if "--glb" in flags:
        glb = os.path.abspath(os.path.join(out, f"{stage}.glb"))
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB")
        print(f"GLB {glb} {os.path.getsize(glb)//1024} KB")
    if "--render" in flags:
        png = os.path.abspath(os.path.join(out, f"{stage}.png"))
        render(png)
        print(f"PNG {png}")


if __name__ == "__main__":
    main()
