"""Check a game animation clip on an armature: does it loop cleanly, does any joint jump between two
frames, and do the feet slide while planted. Prints JSON; exit 0 = clean, 1 = problems, 2 = bad input.

    python anim_check.py --blend hero.blend --rig Rig --action Walk [--loop] [--feet foot.L foot.R] [--tol-mm 5]

--loop: the last frame should hand over to the first (joint positions within --tol-mm, measured
relative to the root bone so root-motion clips work too). If the clip repeats its first pose on the
last frame (common), the check compares last vs first; if not, it compares the step from last to
first with a normal frame-to-frame step.
Pops: a joint moving more than --pop-factor × its usual per-frame speed in one frame (a bad key or
a flipped rotation).
--feet: frames where a foot bone is within --contact-mm of its lowest height count as planted; its
horizontal drift while planted is foot sliding (world space, so use it on clips with root motion,
or on in-place clips that move the whole rig forward).
"""
import argparse, json, os, statistics, sys
import bpy


def cli():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True); p.add_argument("--rig", required=True); p.add_argument("--action")
    p.add_argument("--loop", action="store_true"); p.add_argument("--feet", nargs="*", default=[])
    p.add_argument("--tol-mm", type=float, default=5.0); p.add_argument("--pop-factor", type=float, default=6.0)
    p.add_argument("--contact-mm", type=float, default=20.0)
    return p.parse_args(argv)


def main():
    a = cli()
    if not os.path.isfile(a.blend):
        print(json.dumps({"pass": False, "error": "no such file"})); return 2
    bpy.ops.wm.open_mainfile(filepath=a.blend)
    rig = bpy.data.objects.get(a.rig)
    if not rig or rig.type != "ARMATURE":
        print(json.dumps({"pass": False, "error": f"{a.rig} is not an armature"})); return 2
    if a.action:
        act = bpy.data.actions.get(a.action)
        if not act:
            print(json.dumps({"pass": False, "error": f"no action {a.action}"})); return 2
        rig.animation_data_create(); rig.animation_data.action = act
        if hasattr(rig.animation_data, "action_slot") and act.slots and rig.animation_data.action_slot is None:
            rig.animation_data.action_slot = act.slots[0]
    act = rig.animation_data.action if rig.animation_data else None
    if not act:
        print(json.dumps({"pass": False, "error": "the rig has no active action"})); return 2
    for f in a.feet:
        if f not in rig.pose.bones:
            print(json.dumps({"pass": False, "error": f"no bone {f}"})); return 2
    f0, f1 = (int(round(v)) for v in act.frame_range)
    bones = [b for b in rig.pose.bones if b.bone.use_deform] or list(rig.pose.bones)
    root = next((b for b in rig.pose.bones if b.parent is None), bones[0])
    sc = bpy.context.scene
    world, local = [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        mw = rig.matrix_world
        rootm = root.matrix
        # heads and tails, so the last bone of a chain (a hand, a toe) is measured too
        world.append({b.name: mw @ b.head for b in bones})
        inv = rootm.inverted()
        joints = {}
        for b in bones:
            if b is not root:
                joints[b.name] = inv @ b.head
            joints[b.name + ":tip"] = inv @ b.tail
        local.append(joints)
    tol = a.tol_mm / 1000
    problems, report = [], {"action": act.name, "frames": [f0, f1], "bones": len(bones)}

    # per-frame speed of each joint (root-relative), for pops and the loop step
    steps = {n: [(local[i + 1][n] - local[i][n]).length for i in range(len(local) - 1)] for n in local[0]}
    pops = []
    for n, s in steps.items():
        usual = statistics.median(s) if s else 0
        for i, d in enumerate(s):
            if d > max(usual * a.pop_factor, tol):
                pops.append({"bone": n, "frame": f0 + i + 1, "jump_mm": round(d * 1000, 1)})
    if pops:
        problems.append({"check": "pop", "count": len(pops), "worst": sorted(pops, key=lambda p: -p["jump_mm"])[:5]})

    if a.loop and local and local[0]:
        same = max((local[-1][n] - local[0][n]).length for n in local[0])
        handover = max((local[0][n] - local[-1][n]).length - max(steps[n]) for n in local[0])
        report["loop"] = {"last_vs_first_mm": round(same * 1000, 2)}
        if same > tol and handover > tol:
            worst = max(local[0], key=lambda n: (local[-1][n] - local[0][n]).length)
            problems.append({"check": "loop", "worst_bone": worst, "error_mm": round(same * 1000, 1),
                             "detail": "last frame doesn't lead back into the first"})

    for foot in a.feet:
        zs = [w[foot].z for w in world] if foot in world[0] else [((rig.matrix_world @ rig.pose.bones[foot].head).z)]
        low = min(zs)
        slide, frames = 0.0, 0
        for i in range(len(world) - 1):
            if zs[i] - low <= a.contact_mm / 1000 and zs[i + 1] - low <= a.contact_mm / 1000:
                d = world[i + 1][foot] - world[i][foot]
                slide += (d.x ** 2 + d.y ** 2) ** 0.5; frames += 1
        report.setdefault("feet", []).append({"bone": foot, "planted_frames": frames, "slide_mm": round(slide * 1000, 1)})
        if slide > tol:
            problems.append({"check": "foot_slide", "bone": foot, "slide_mm": round(slide * 1000, 1)})

    report["problems"] = problems; report["pass"] = not problems
    print(json.dumps(report, indent=1))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
