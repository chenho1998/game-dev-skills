#!/usr/bin/env python3
"""Checks for 2D game art (sprites, tiles, UI, backgrounds). Needs Pillow (pip install pillow).

    python asset_tool.py report art/ [--max-size 2048] [--pixel-art] [--json out.json]
        Per image: size, power-of-two, alpha, empty padding around the content, colour count,
        exact duplicates. Exit 1 if an image breaks a rule.

    python asset_tool.py sheet art/ --out sheet.png [--cell 160] [--bg checker|dark|light]
        A contact sheet of every image with its name, to review a set side by side.

    python asset_tool.py manifest art/ assets.json
        Every shipped file must have an entry with source, licence and author; flags files with no
        entry, entries with no file, and licences that need attention.
"""
import argparse, hashlib, json, os, sys

try:
    from PIL import Image, ImageDraw
except ImportError:
    print(json.dumps({"error": "Pillow not installed: pip install pillow"})); sys.exit(2)

EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tga")


def images(folder):
    for d, _, files in os.walk(folder):
        for f in sorted(files):
            if f.lower().endswith(EXTS):
                yield os.path.join(d, f)


def pow2(n):
    return n > 0 and n & (n - 1) == 0


def report(a):
    rows, problems, seen = [], [], {}
    for p in images(a.folder):
        rel = os.path.relpath(p, a.folder)
        with Image.open(p) as im:
            im.load()
            w, h = im.size
            rgba = im.convert("RGBA")
            alpha = rgba.getchannel("A")
            has_alpha = alpha.getextrema()[0] < 255
            bbox = alpha.getbbox() if has_alpha else (0, 0, w, h)
            colours = rgba.getcolors(maxcolors=4096)
            ncol = len(colours) if colours else ">4096"
            digest = hashlib.sha1(rgba.tobytes()).hexdigest()
        row = {"file": rel, "size": [w, h], "pow2": pow2(w) and pow2(h), "alpha": has_alpha,
               "colours": ncol, "kb": round(os.path.getsize(p) / 1024, 1)}
        issues = []
        if max(w, h) > a.max_size:
            issues.append(f"larger than {a.max_size}px")
        if bbox is None:
            issues.append("fully transparent")
        elif has_alpha:
            pad = [bbox[0], bbox[1], w - bbox[2], h - bbox[3]]
            row["padding_ltrb"] = pad
            used = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) / (w * h)
            if used < a.min_fill and min(w, h) >= 32:
                issues.append(f"content fills only {used:.0%} of the canvas (trim or pack tighter)")
            if min(pad) == 0 and not rel.lower().startswith(("tile", "tiles/")) and "tile" not in rel.lower():
                row["touches_edge"] = True       # fine for tiles; for sprites it can bleed when filtered
        if a.pixel_art:
            if colours and len(colours) > 64:
                issues.append(f"{len(colours)} colours (pixel art palette over 64: soft scaling or anti-aliasing crept in)")
            if has_alpha and any(0 < c[1][3] < 255 for c in (colours or [])):
                issues.append("semi-transparent pixels (pixel art should be fully on or off)")
        if digest in seen:
            issues.append(f"identical to {seen[digest]}")
        else:
            seen[digest] = rel
        if issues:
            row["issues"] = issues
            problems.append({"file": rel, "issues": issues})
        rows.append(row)
    out = {"folder": a.folder, "images": len(rows), "problems": problems, "rows": rows, "pass": not problems}
    if a.json:
        json.dump(out, open(a.json, "w"), indent=1)
        out = {k: v for k, v in out.items() if k != "rows"}
    return out, (0 if not problems else 1)


def checker(size, tile=8):
    bg = Image.new("RGBA", size, (200, 200, 200, 255))
    d = ImageDraw.Draw(bg)
    for y in range(0, size[1], tile):
        for x in range(0, size[0], tile):
            if (x // tile + y // tile) % 2:
                d.rectangle([x, y, x + tile - 1, y + tile - 1], fill=(150, 150, 150, 255))
    return bg


def sheet(a):
    files = list(images(a.folder))
    if not files:
        return {"error": "no images"}, 2
    cols = max(1, min(a.columns, len(files)))
    rows = (len(files) + cols - 1) // cols
    label = 18
    W, H = cols * a.cell, rows * (a.cell + label)
    base = {"dark": Image.new("RGBA", (W, H), (24, 24, 28, 255)), "light": Image.new("RGBA", (W, H), (245, 245, 240, 255))}.get(a.bg) or checker((W, H))
    d = ImageDraw.Draw(base)
    ink = (230, 230, 230, 255) if a.bg == "dark" else (20, 20, 20, 255)
    for i, p in enumerate(files):
        with Image.open(p) as im:
            im = im.convert("RGBA")
            scale = min((a.cell - 8) / im.width, (a.cell - 8) / im.height)
            nearest = a.nearest or (im.width <= 64 and im.height <= 64)
            if scale >= 1 and nearest:
                scale = max(1, int(scale))          # whole-number zoom keeps pixel art crisp
            im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))),
                           Image.NEAREST if nearest else Image.LANCZOS)
        cx, cy = (i % cols) * a.cell, (i // cols) * (a.cell + label)
        base.alpha_composite(im, (cx + (a.cell - im.width) // 2, cy + (a.cell - im.height) // 2))
        name = os.path.relpath(p, a.folder)
        d.text((cx + 4, cy + a.cell + 2), name if len(name) <= a.cell // 7 else name[: a.cell // 7 - 1] + "…", fill=ink)
    base.convert("RGB").save(a.out)
    return {"sheet": a.out, "images": len(files), "size": [W, H]}, 0


NEEDS_CARE = ("cc-by-nc", "cc-by-nd", "non-commercial", "personal", "editorial", "unknown", "")


def manifest(a):
    data = json.load(open(a.manifest, encoding="utf-8"))
    entries = {e["file"]: e for e in data.get("assets", [])}
    files = {os.path.relpath(p, a.folder).replace("\\", "/") for p in images(a.folder)}
    missing = sorted(files - set(entries))
    stale = sorted(set(entries) - files)
    incomplete, attention = [], []
    for f, e in entries.items():
        if f not in files:
            continue
        lack = [k for k in ("source", "licence", "author") if not str(e.get(k, "")).strip()]
        if lack:
            incomplete.append({"file": f, "missing": lack})
        lic = "-".join(str(e.get("licence", "")).lower().split())
        if any(lic == n or (n and n in lic) for n in NEEDS_CARE):
            attention.append({"file": f, "licence": e.get("licence", ""), "why": "not clearly usable in a commercial game"})
        if e.get("source") == "ai" and not e.get("tool"):
            incomplete.append({"file": f, "missing": ["tool (which AI tool and its terms)"]})
    ok = not (missing or incomplete or attention)
    return {"files": len(files), "no_entry": missing, "entry_without_file": stale, "incomplete": incomplete,
            "licence_attention": attention, "pass": ok}, (0 if ok else 1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("report"); r.add_argument("folder"); r.add_argument("--max-size", type=int, default=2048)
    r.add_argument("--pixel-art", action="store_true"); r.add_argument("--json")
    r.add_argument("--min-fill", type=float, default=0.25, help="flag sprites whose content covers less of the canvas")
    sh = s.add_parser("sheet"); sh.add_argument("folder"); sh.add_argument("--out", required=True)
    sh.add_argument("--cell", type=int, default=160); sh.add_argument("--columns", type=int, default=8)
    sh.add_argument("--bg", choices=["checker", "dark", "light"], default="checker"); sh.add_argument("--nearest", action="store_true")
    m = s.add_parser("manifest"); m.add_argument("folder"); m.add_argument("manifest")
    a = p.parse_args()
    out, code = {"report": report, "sheet": sheet, "manifest": manifest}[a.cmd](a)
    print(json.dumps(out, indent=1)); sys.exit(code)


if __name__ == "__main__":
    main()
