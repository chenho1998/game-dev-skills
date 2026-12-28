#!/usr/bin/env python3
"""Find what makes a Unity build big. Python 3.8+, no packages.

    python build_size.py log Editor.log [--previous old_Editor.log] [--top 15] [--budget-mb 150]
        Reads the "Build Report" Unity writes to the Editor log after a build: size per category
        and the largest assets. With --previous, shows what grew. Exit 1 if over --budget-mb.

    python build_size.py scan <project> [--platform Android] [--max-texture 2048]
        Reads import settings in .meta files (no Editor needed) and lists the usual causes:
        textures above the limit or uncompressed, Read/Write meshes and textures, uncompressed or
        decompress-on-load audio, and everything in Resources/ and StreamingAssets/ (always shipped).
        Exit 1 if anything is flagged.

Editor log: Windows %LOCALAPPDATA%\\Unity\\Editor\\Editor.log, macOS ~/Library/Logs/Unity/Editor.log,
Linux ~/.config/unity3d/Editor.log, or the -logFile you passed in batch mode.
"""
import argparse, json, os, re, sys

UNITS = {"b": 1 / 1048576, "kb": 1 / 1024, "mb": 1.0, "gb": 1024.0}


def mb(num, unit):
    return float(num) * UNITS[unit.lower()]


def parse_log(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    start = text.rfind("Build Report")          # last build in the log
    if start < 0:
        raise ValueError(f"{path}: no 'Build Report' section (build once with this log, or check the -logFile path)")
    block = text[start:]
    cats, assets, total = {}, [], {}
    size = r"([\d.]+)\s*(b|kb|mb|gb)"
    for line in block.splitlines()[1:]:
        m = re.match(rf"^\s*([A-Za-z][A-Za-z /]+?)\s+{size}\s+([\d.]+)%", line, re.I)
        if m and not assets:
            cats[m.group(1).strip()] = round(mb(m.group(2), m.group(3)), 3)
            continue
        m = re.match(rf"^\s*(Complete build size|Total compressed size|Total User Assets)\s+{size}", line, re.I)
        if m:
            total[m.group(1)] = round(mb(m.group(2), m.group(3)), 3)
            continue
        m = re.match(rf"^\s*{size}\s+([\d.<]+)%\s+(\S.*)$", line, re.I)
        if m:
            assets.append({"mb": round(mb(m.group(1), m.group(2)), 3), "path": m.group(4).strip()})
            continue
        if assets and line.strip() and not line.startswith(" ") and not re.match(r"^\s*[\d.]", line):
            break                                  # end of the asset list
    cats.pop("Total User Assets", None)
    return {"categories_mb": cats, "totals_mb": total, "assets": assets}


def cmd_log(a):
    cur = parse_log(a.log)
    out = {"log": a.log, "totals_mb": cur["totals_mb"],
           "categories_mb": dict(sorted(cur["categories_mb"].items(), key=lambda kv: -kv[1])),
           "largest": sorted(cur["assets"], key=lambda x: -x["mb"])[:a.top]}
    if a.previous:
        old = parse_log(a.previous)
        out["category_change_mb"] = {k: round(v - old["categories_mb"].get(k, 0), 3)
                                     for k, v in cur["categories_mb"].items() if abs(v - old["categories_mb"].get(k, 0)) > 0.01}
        oldp = {x["path"]: x["mb"] for x in old["assets"]}
        grew = [{"path": x["path"], "mb": x["mb"], "was_mb": oldp.get(x["path"], 0)} for x in cur["assets"]
                if x["mb"] - oldp.get(x["path"], 0) > 0.05]
        out["grew"] = sorted(grew, key=lambda g: -(g["mb"] - g["was_mb"]))[:a.top]
    build = cur["totals_mb"].get("Complete build size") or cur["totals_mb"].get("Total compressed size")
    out["pass"] = not (a.budget_mb and build and build > a.budget_mb)
    if not out["pass"]:
        out["over_budget_mb"] = round(build - a.budget_mb, 2)
    return out, (0 if out["pass"] else 1)


def read_meta(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def platform_block(meta, platform):
    """Return the platformSettings entry for `platform` if overridden, else the default one."""
    entries = re.split(r"\n\s*- serializedVersion:", meta)
    default = None
    for e in entries:
        m = re.search(r"buildTarget:\s*(\S+)", e)
        if not m:
            continue
        if m.group(1) == platform and re.search(r"overridden:\s*1", e):
            return e
        if m.group(1) == "DefaultTexturePlatform":
            default = e
    return default or meta


def ival(block, key, default=None):
    m = re.search(rf"\b{key}:\s*(-?\d+)", block)
    return int(m.group(1)) if m else default


TEX = (".png", ".jpg", ".jpeg", ".tga", ".psd", ".tif", ".tiff", ".exr", ".hdr", ".bmp", ".gif")
AUDIO = (".wav", ".mp3", ".ogg", ".aif", ".aiff", ".flac")
MODEL = (".fbx", ".obj", ".blend", ".glb", ".gltf", ".dae")


def cmd_scan(a):
    root = os.path.join(a.project, "Assets")
    if not os.path.isdir(root):
        return {"problems": [f"{a.project}: no Assets folder"]}, 2
    flags = {"texture_over_limit": [], "texture_uncompressed": [], "read_write": [], "audio": [], "always_included": []}
    always_mb = 0.0
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".") and not x.endswith("~")]
        parts = os.path.relpath(d, a.project).replace("\\", "/").split("/")
        always = "Resources" in parts or (len(parts) > 1 and parts[1] == "StreamingAssets")
        for f in files:
            if f.endswith(".meta"):
                continue
            p = os.path.join(d, f); rel = os.path.relpath(p, a.project).replace("\\", "/")
            size_mb = os.path.getsize(p) / 1048576
            if always:
                always_mb += size_mb
                flags["always_included"].append({"path": rel, "mb": round(size_mb, 2)})
            meta = read_meta(p + ".meta")
            ext = os.path.splitext(f)[1].lower()
            if ext in TEX and "TextureImporter" in meta:
                blk = platform_block(meta, a.platform)
                mx = ival(blk, "maxTextureSize", 2048)
                if mx > a.max_texture:
                    flags["texture_over_limit"].append({"path": rel, "max_size": mx, "limit": a.max_texture})
                if ival(blk, "textureCompression", 1) == 0:
                    flags["texture_uncompressed"].append({"path": rel})
                if ival(meta, "isReadable", 0) == 1:
                    flags["read_write"].append({"path": rel, "kind": "texture"})
            elif ext in MODEL and "ModelImporter" in meta:
                if ival(meta, "isReadable", 0) == 1:
                    flags["read_write"].append({"path": rel, "kind": "mesh"})
            elif ext in AUDIO and "AudioImporter" in meta:
                load = ival(meta, "loadType", 0); fmt = ival(meta, "compressionFormat", 1)
                why = []
                if fmt == 0:
                    why.append("PCM (uncompressed)")
                if load == 0 and size_mb > 1:
                    why.append("Decompress On Load on a long clip (use Compressed In Memory or Streaming)")
                if why:
                    flags["audio"].append({"path": rel, "mb_source": round(size_mb, 2), "why": why})
    flags["always_included"].sort(key=lambda x: -x["mb"])
    flags["always_included"] = flags["always_included"][:20]
    flagged = any(flags[k] for k in ("texture_over_limit", "texture_uncompressed", "read_write", "audio"))
    out = {"project": os.path.abspath(a.project), "platform": a.platform, **flags,
           "always_included_mb": round(always_mb, 2), "pass": not flagged}
    return out, (1 if flagged else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("log"); l.add_argument("log"); l.add_argument("--previous")
    l.add_argument("--top", type=int, default=15); l.add_argument("--budget-mb", type=float)
    s = sub.add_parser("scan"); s.add_argument("project"); s.add_argument("--platform", default="Android")
    s.add_argument("--max-texture", type=int, default=2048)
    a = p.parse_args()
    try:
        out, code = cmd_log(a) if a.cmd == "log" else cmd_scan(a)
    except (OSError, ValueError) as e:
        out, code = {"error": str(e), "pass": False}, 2
    print(json.dumps(out, indent=1))
    sys.exit(code)


if __name__ == "__main__":
    main()
