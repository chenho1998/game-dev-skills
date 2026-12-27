#!/usr/bin/env python3
"""Frame checks for game captures, trailers and loops. Needs numpy and Pillow only.

  python frame_checks.py probe  still.png --target D97757 [--box x0 y0 x1 y1] [--tol 0.08]
  python frame_checks.py same   a.png b.png [--tol 0.5]          same frame rendered twice must match
  python frame_checks.py seam   frames/ [--pattern "*.png"]      loop: last->first jump vs normal steps
  python frame_checks.py flicker frames/ [--k 3]                 frames that jump far more than neighbours
  python frame_checks.py sheet  frames/ out.png [--every 10] [--cols 6] [--width 320]

Exit code 0 = pass, 1 = check failed, 2 = bad input. Diffs are mean absolute RGB difference on a 0-255 scale.
"""
import argparse, glob, os, sys
import numpy as np
from PIL import Image, ImageDraw


def load(path, shrink=1):
    im = Image.open(path).convert("RGB")
    if shrink > 1:
        im = im.reduce(shrink)
    return np.asarray(im).astype(np.float32)


def frames_in(folder, pattern):
    files = sorted(glob.glob(os.path.join(folder, pattern)))
    if len(files) < 3:
        sys.exit(f"need at least 3 frames in {folder} matching {pattern}, found {len(files)}")
    return files


def hex_rgb(h):
    h = h.lstrip("#")
    if len(h) != 6:
        sys.exit(f"bad hex colour: {h}")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


def to_hsv(rgb):  # rgb in 0..1, shape (..., 3)
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)
    return h, s, mx


def cmd_probe(a):
    img = load(a.image) / 255
    if a.box:
        x0, y0, x1, y1 = a.box
        img = img[y0:y1, x0:x1]
    target = hex_rgb(a.target)
    th, ts, _ = (float(v[0]) for v in to_hsv(target[None, :]))
    h, s, v = to_hsv(img)
    hue_gap = np.abs((h - th + 180) % 360 - 180)
    mask = (hue_gap < a.hue_tol) & (s > ts * 0.4) & (v > 0.2)
    if mask.sum() < 50:
        print(f"only {int(mask.sum())} pixels near the target hue: pass --box around the object")
        return 2
    px = img[mask]
    bright = px.max(-1)
    lit = px[bright >= np.percentile(bright, 40)]  # skip the shadowed side
    med = np.median(lit, 0)
    dist = float(np.linalg.norm(med - target))
    hexs = "#%02X%02X%02X" % tuple(int(round(c * 255)) for c in np.clip(med, 0, 1))
    scale = target / np.maximum(med, 1e-4)
    print(f"target #{a.target.upper().lstrip('#')}  lit median {hexs}  distance {dist:.3f} (tol {a.tol})  pixels {len(lit)}")
    print("to match, multiply base colour by  R x%.2f  G x%.2f  B x%.2f  (fix the material, not the light)" % tuple(scale))
    ok = dist <= a.tol
    print("OK" if ok else "CHECK: lit colour is off target")
    return 0 if ok else 1


def cmd_same(a):
    x, y = load(a.a), load(a.b)
    if x.shape != y.shape:
        print(f"CHECK: sizes differ {x.shape} vs {y.shape}")
        return 1
    d = np.abs(x - y)
    mean, mx = float(d.mean()), float(d.max())
    changed = float((d.max(-1) > 8).mean() * 100)
    print(f"mean diff {mean:.3f}  max {mx:.0f}  pixels changed {changed:.2f}%  (tol {a.tol})")
    ok = mean <= a.tol
    print("OK: frame is reproducible" if ok else "CHECK: same time gave a different frame (timers, Date.now, unseeded random, leftover state?)")
    return 0 if ok else 1


def steps_of(files):
    fr = [load(f, 4) for f in files]
    steps = np.array([np.abs(b - a).mean() for a, b in zip(fr, fr[1:])])
    return fr, steps


def cmd_seam(a):
    files = frames_in(a.dir, a.pattern)
    fr, steps = steps_of(files)
    seam = float(np.abs(fr[0] - fr[-1]).mean())
    p10, p90 = np.percentile(steps, [10, 90])
    print(f"{len(files)} frames  neighbour steps p10 {p10:.2f} p90 {p90:.2f}  seam {seam:.2f}")
    ok = seam <= p90
    print("OK: loop is seamless" if ok else "CHECK: the loop jumps from the last frame to the first")
    return 0 if ok else 1


def cmd_flicker(a):
    files = frames_in(a.dir, a.pattern)
    _, steps = steps_of(files)
    med = float(np.median(steps))
    limit = max(med * a.k, 1.0)
    bad = []
    for i in range(1, len(steps) - 1):  # a spike up then back down = one odd frame
        if steps[i - 1] > limit and steps[i] > limit:
            bad.append(i)
    print(f"{len(files)} frames  median step {med:.2f}  spike limit {limit:.2f}")
    for i in bad:
        print(f"  odd frame {os.path.basename(files[i])}: {steps[i-1]:.2f} in, {steps[i]:.2f} out")
    cuts = [i + 1 for i in range(len(steps)) if steps[i] > limit and (i + 1) not in bad and i not in bad]
    if cuts:
        print("  big single jumps (cut or pop-in?): " + ", ".join(os.path.basename(files[i]) for i in cuts[:20]))
    print("OK" if not bad else f"CHECK: {len(bad)} frame(s) differ from both neighbours")
    return 0 if not bad else 1


def cmd_sheet(a):
    files = frames_in(a.dir, a.pattern)[::a.every]
    thumbs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        h = round(im.height * a.width / im.width)
        im = im.resize((a.width, h))
        ImageDraw.Draw(im).text((6, 4), os.path.basename(f), fill=(255, 255, 0))
        thumbs.append(im)
    cols = min(a.cols, len(thumbs))
    rows = -(-len(thumbs) // cols)
    tw, th = thumbs[0].size
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
    for i, t in enumerate(thumbs):
        sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
    sheet.save(a.out)
    print(f"wrote {a.out}: {len(thumbs)} frames, {cols}x{rows}")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("probe"); s.add_argument("image"); s.add_argument("--target", required=True)
    s.add_argument("--box", nargs=4, type=int); s.add_argument("--hue-tol", type=float, default=14)
    s.add_argument("--tol", type=float, default=0.08)
    s = sub.add_parser("same"); s.add_argument("a"); s.add_argument("b"); s.add_argument("--tol", type=float, default=0.5)
    for name in ("seam", "flicker"):
        s = sub.add_parser(name); s.add_argument("dir"); s.add_argument("--pattern", default="*.png")
        if name == "flicker":
            s.add_argument("--k", type=float, default=3.0)
    s = sub.add_parser("sheet"); s.add_argument("dir"); s.add_argument("out"); s.add_argument("--pattern", default="*.png")
    s.add_argument("--every", type=int, default=10); s.add_argument("--cols", type=int, default=6)
    s.add_argument("--width", type=int, default=320)
    a = p.parse_args()
    return {"probe": cmd_probe, "same": cmd_same, "seam": cmd_seam, "flicker": cmd_flicker, "sheet": cmd_sheet}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
