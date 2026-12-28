"""Scatter props (trees, rocks, grass clumps) over a ground mesh with an editable Geometry Nodes
modifier. Re-running with another --seed or --density changes the same modifier, so the setup stays
editable in Blender. Saves to --out (never the input) and prints JSON with the instance count.

    python scatter.py --blend level.blend --ground Terrain --protos Tree_A Tree_B Rock --density 0.4 --seed 7 --out level_scattered.blend
    python scatter.py ... --max-slope 25 --scale 0.8 1.3 --realize   (realize = real geometry, for export)

Density is instances per square metre of ground. --max-slope (degrees) keeps props off steep faces.
The prototypes go in a collection "scatter_<ground>" and are hidden from render; instances pick a
random prototype, a random spin around Z and a random scale in the --scale range. Without --realize
the result exports to glTF as instances (EXT_mesh_gpu_instancing in the exporter options), which
keeps file size and draw calls down; --realize bakes real meshes for engines that need them.
"""
import argparse, json, math, os, sys
import bpy


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--ground", required=True); p.add_argument("--protos", nargs="+", required=True)
    p.add_argument("--density", type=float, default=0.3); p.add_argument("--seed", type=int, default=0)
    p.add_argument("--scale", nargs=2, type=float, default=[0.8, 1.2]); p.add_argument("--max-slope", type=float, default=90.0)
    p.add_argument("--realize", action="store_true"); p.add_argument("--out", required=True)
    return p.parse_args(argv)


def socket(group, name, kind, in_out="INPUT", default=None, lo=None, hi=None):
    s = group.interface.new_socket(name=name, in_out=in_out, socket_type=kind)
    if default is not None:
        s.default_value = default
    if lo is not None:
        s.min_value = lo
    if hi is not None:
        s.max_value = hi
    return s


def build_group(name, coll):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    socket(g, "Geometry", "NodeSocketGeometry")
    socket(g, "Density", "NodeSocketFloat", default=0.3, lo=0.0)
    socket(g, "Seed", "NodeSocketInt", default=0)
    socket(g, "Scale Min", "NodeSocketFloat", default=0.8, lo=0.0)
    socket(g, "Scale Max", "NodeSocketFloat", default=1.2, lo=0.0)
    socket(g, "Max Slope", "NodeSocketFloat", default=math.radians(90), lo=0.0)
    socket(g, "Realize", "NodeSocketBool", default=False)
    socket(g, "Geometry", "NodeSocketGeometry", in_out="OUTPUT")
    N, L = g.nodes, g.links
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    # keep faces flat enough: angle between face normal and +Z below Max Slope
    normal = N.new("GeometryNodeInputNormal")
    up = N.new("FunctionNodeInputVector"); up.vector = (0, 0, 1)
    dot = N.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"   # = cos(slope) for unit normals
    L.new(normal.outputs[0], dot.inputs[0]); L.new(up.outputs[0], dot.inputs[1])
    cos_max = N.new("ShaderNodeMath"); cos_max.operation = "COSINE"
    L.new(gi.outputs["Max Slope"], cos_max.inputs[0])
    flat = N.new("FunctionNodeCompare"); flat.data_type = "FLOAT"; flat.operation = "GREATER_EQUAL"
    L.new(dot.outputs["Value"], flat.inputs[0]); L.new(cos_max.outputs[0], flat.inputs[1])
    dist = N.new("GeometryNodeDistributePointsOnFaces"); dist.distribute_method = "RANDOM"
    L.new(gi.outputs["Geometry"], dist.inputs["Mesh"]); L.new(flat.outputs[0], dist.inputs["Selection"])
    L.new(gi.outputs["Density"], dist.inputs["Density"]); L.new(gi.outputs["Seed"], dist.inputs["Seed"])
    info = N.new("GeometryNodeCollectionInfo"); info.inputs["Separate Children"].default_value = True
    info.inputs["Reset Children"].default_value = True; info.inputs["Collection"].default_value = coll
    inst = N.new("GeometryNodeInstanceOnPoints"); inst.inputs["Pick Instance"].default_value = True
    L.new(dist.outputs["Points"], inst.inputs["Points"]); L.new(info.outputs[0], inst.inputs["Instance"])
    def seed_plus(k):
        """Seed + k, so pick, spin and scale don't draw the same random numbers."""
        add = N.new("ShaderNodeMath"); add.operation = "ADD"; add.inputs[1].default_value = k
        L.new(gi.outputs["Seed"], add.inputs[0])
        return add.outputs[0]

    pick = N.new("FunctionNodeRandomValue"); pick.data_type = "INT"
    pick.inputs["Min"].default_value = 0; pick.inputs["Max"].default_value = 10000
    L.new(seed_plus(1), pick.inputs["Seed"]); L.new(pick.outputs["Value"], inst.inputs["Instance Index"])
    spin = N.new("FunctionNodeRandomValue"); spin.data_type = "FLOAT_VECTOR"
    spin.inputs["Min"].default_value = (0, 0, 0); spin.inputs["Max"].default_value = (0, 0, math.tau)
    L.new(seed_plus(2), spin.inputs["Seed"]); L.new(spin.outputs["Value"], inst.inputs["Rotation"])
    size = N.new("FunctionNodeRandomValue"); size.data_type = "FLOAT"
    L.new(gi.outputs["Scale Min"], size.inputs["Min"]); L.new(gi.outputs["Scale Max"], size.inputs["Max"])
    L.new(seed_plus(3), size.inputs["Seed"]); L.new(size.outputs["Value"], inst.inputs["Scale"])
    real = N.new("GeometryNodeRealizeInstances")
    L.new(inst.outputs[0], real.inputs[0])
    sw = N.new("GeometryNodeSwitch"); sw.input_type = "GEOMETRY"
    L.new(gi.outputs["Realize"], sw.inputs["Switch"]); L.new(inst.outputs["Instances"], sw.inputs["False"]); L.new(real.outputs[0], sw.inputs["True"])
    join = N.new("GeometryNodeJoinGeometry")
    L.new(sw.outputs[0], join.inputs[0]); L.new(gi.outputs["Geometry"], join.inputs[0])
    L.new(join.outputs[0], go.inputs["Geometry"])
    return g


def set_input(mod, name, value):
    """Set a modifier input by its socket name. Blender 5.x keeps the values under
    mod.properties.inputs.<identifier>.value; 4.x used mod[identifier]."""
    for item in mod.node_group.interface.items_tree:
        if getattr(item, "in_out", None) == "INPUT" and item.name == name:
            props = getattr(mod, "properties", None)
            if props is not None and hasattr(props.inputs, item.identifier):
                getattr(props.inputs, item.identifier).value = value
            else:
                mod[item.identifier] = value
            return
    raise KeyError(name)


def main():
    a = cli()
    if not os.path.isfile(a.blend) or os.path.abspath(a.out) == os.path.abspath(a.blend):
        print(json.dumps({"pass": False, "error": "need an existing --blend and a different --out"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    ground = bpy.data.objects.get(a.ground)
    protos = [bpy.data.objects.get(n) for n in a.protos]
    if not ground or ground.type != "MESH" or not all(protos):
        print(json.dumps({"pass": False, "error": "ground must be a mesh and every proto must exist"})); return 2
    cname = f"scatter_{ground.name}"
    coll = bpy.data.collections.get(cname) or bpy.data.collections.new(cname)
    if cname not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    for p in protos:
        if p.name not in coll.objects:
            coll.objects.link(p)
        p.hide_render = True
    gname = f"scatter_{ground.name}_nodes"
    mod = ground.modifiers.get("scatter")
    if mod is None:
        mod = ground.modifiers.new("scatter", "NODES")
        mod.node_group = bpy.data.node_groups.get(gname) or build_group(gname, coll)
    set_input(mod, "Density", a.density); set_input(mod, "Seed", a.seed)
    set_input(mod, "Scale Min", a.scale[0]); set_input(mod, "Scale Max", a.scale[1])
    set_input(mod, "Max Slope", math.radians(a.max_slope)); set_input(mod, "Realize", a.realize)
    ground.update_tag(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    count = sum(1 for inst in dg.object_instances if inst.is_instance and inst.parent and inst.parent.original == ground)
    ev = ground.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); tris = len(me.loop_triangles); ev.to_mesh_clear()
    bpy.ops.wm.save_as_mainfile(filepath=a.out, copy=True)
    print(json.dumps({"pass": True, "saved": a.out, "instances": count, "ground_plus_realized_tris": tris,
                      "density": a.density, "seed": a.seed, "realize": a.realize}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
