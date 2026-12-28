"""Bake game texture maps onto a low-poly mesh with Cycles (CPU is fine). Never overwrites the .blend.

    python bake_maps.py --blend prop.blend --low Crate_low [--high Crate_high] --maps normal ao --size 1024 --out textures/
    python bake_maps.py --blend prop.blend --low Crate --maps ao --size 512 --out textures/

--high: detail comes from this mesh (selected-to-active bake); without it maps are baked from the
low mesh itself (AO only makes sense then). --extrusion (m) pushes the bake rays out from the low
mesh; raise it if the normal map shows holes, lower it if details from far away leak in.
Maps: normal (OpenGL / +Y, the glTF and Unity convention), ao, roughness, base (diffuse colour
only). Writes <low>_<map>.png per map and, with --pack-orm, <low>_orm.png (R = AO, G = roughness,
B = metallic 0) for glTF's occlusion/metallic-roughness slots. Prints JSON; exit 2 on bad input.
"""
import argparse, json, os, sys
import bpy
import numpy as np


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--low", required=True); p.add_argument("--high")
    p.add_argument("--maps", nargs="+", default=["normal", "ao"], choices=["normal", "ao", "roughness", "base"])
    p.add_argument("--size", type=int, default=1024); p.add_argument("--samples", type=int, default=32)
    p.add_argument("--extrusion", type=float, default=0.02); p.add_argument("--margin", type=int, default=8)
    p.add_argument("--out", required=True); p.add_argument("--pack-orm", action="store_true")
    return p.parse_args(argv)


BAKE_TYPE = {"normal": "NORMAL", "ao": "AO", "roughness": "ROUGHNESS", "base": "DIFFUSE"}


def target_node(mat, img):
    """An unconnected image node, made active so Cycles bakes into it."""
    if not mat.use_nodes:
        mat.use_nodes = True
    nt = mat.node_tree
    node = nt.nodes.get("bake_target") or nt.nodes.new("ShaderNodeTexImage")
    node.name = "bake_target"; node.image = img; node.select = True
    nt.nodes.active = node
    return node


def main():
    a = cli()
    if not os.path.isfile(a.blend):
        print(json.dumps({"pass": False, "error": "no such file"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    low = bpy.data.objects.get(a.low); high = bpy.data.objects.get(a.high) if a.high else None
    if not low or low.type != "MESH" or (a.high and (not high or high.type != "MESH")):
        print(json.dumps({"pass": False, "error": "low/high must be mesh objects"})); return 2
    if not low.data.uv_layers:
        print(json.dumps({"pass": False, "error": f"{low.name} has no UV map: unwrap it first"})); return 2
    if not low.material_slots or not low.material_slots[0].material:
        mat = bpy.data.materials.new(f"{low.name}_baked"); low.data.materials.clear(); low.data.materials.append(mat)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = a.samples
    bk = sc.render.bake
    bk.margin = a.margin
    bk.use_selected_to_active = high is not None
    bk.cage_extrusion = a.extrusion
    bk.normal_space = "TANGENT"; bk.normal_r, bk.normal_g, bk.normal_b = "POS_X", "POS_Y", "POS_Z"
    os.makedirs(a.out, exist_ok=True)

    bpy.ops.object.select_all(action="DESELECT")
    if high:
        high.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low

    written, pixels = [], {}
    for m in a.maps:
        img = bpy.data.images.new(f"{low.name}_{m}", a.size, a.size, alpha=False, float_buffer=(m == "normal"))
        img.colorspace_settings.name = "sRGB" if m == "base" else "Non-Color"
        for slot in low.material_slots:
            if slot.material:
                target_node(slot.material, img)
        kwargs = {"type": BAKE_TYPE[m]}
        if m == "base":
            kwargs["pass_filter"] = {"COLOR"}
        bpy.ops.object.bake(**kwargs)
        path = os.path.join(os.path.abspath(a.out), f"{low.name}_{m}.png")
        img.filepath_raw = path; img.file_format = "PNG"; img.save()
        arr = np.array(img.pixels[:], dtype=np.float32).reshape(a.size, a.size, 4)
        pixels[m] = arr
        written.append({"map": m, "file": path, "mean_rgb": [round(float(v), 3) for v in arr[..., :3].mean((0, 1))]})

    if a.pack_orm:
        size = a.size
        orm = np.zeros((size, size, 4), np.float32); orm[..., 3] = 1
        orm[..., 0] = pixels["ao"][..., 0] if "ao" in pixels else 1.0
        orm[..., 1] = pixels["roughness"][..., 0] if "roughness" in pixels else 0.5
        orm[..., 2] = 0.0
        img = bpy.data.images.new(f"{low.name}_orm", size, size, alpha=False)
        img.colorspace_settings.name = "Non-Color"; img.pixels.foreach_set(orm.ravel())
        path = os.path.join(os.path.abspath(a.out), f"{low.name}_orm.png")
        img.filepath_raw = path; img.file_format = "PNG"; img.save()
        written.append({"map": "orm", "file": path})
    # a flat-blue normal map (mean near 0.5, 0.5, 1.0) means the high mesh added no detail
    print(json.dumps({"pass": True, "low": low.name, "high": high.name if high else None, "maps": written}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
