#!/usr/bin/env python3
"""Checkpoints for a game an agent is building, so long work survives interruptions and bad changes.
Python 3.8+, no packages. Works in folders that aren't git repos (and alongside git when they are).

    python checkpoint.py save "first playable: rider moves, orders spawn" [--root .]
    python checkpoint.py list
    python checkpoint.py diff 3            # files changed since checkpoint 3
    python checkpoint.py restore 3         # put checkpoint 3 back (the current state is saved first)

Snapshots go to .checkpoints/<n>-<slug>/ with a manifest; every save and restore is appended to
PROGRESS.md so the next session (or person) can see what happened. Skips node_modules, build output,
.git, Library/ (Unity) and the checkpoints themselves.
"""
import argparse, datetime, hashlib, json, os, re, shutil, sys

SKIP_DIRS = {".git", ".checkpoints", "node_modules", "dist", "build", "Library", "Temp", "Obj", "obj", "Logs", ".venv", "__pycache__"}
MAX_FILE = 20 * 1024 * 1024


def tracked(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith(".cache"))
        for f in sorted(files):
            full = os.path.join(d, f)
            rel = os.path.relpath(full, root).replace("\\", "/")
            if rel == "PROGRESS.md" or os.path.getsize(full) > MAX_FILE:
                continue
            yield rel, full


def digest(path):
    h = hashlib.sha1()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def cp_dir(root):
    return os.path.join(root, ".checkpoints")


def all_cps(root):
    d = cp_dir(root)
    if not os.path.isdir(d):
        return []
    out = []
    for name in os.listdir(d):
        m = re.match(r"^(\d+)-", name)
        if m and os.path.exists(os.path.join(d, name, "manifest.json")):
            out.append((int(m.group(1)), name))
    return sorted(out)


def log(root, line):
    with open(os.path.join(root, "PROGRESS.md"), "a", encoding="utf-8") as fh:
        fh.write(f"- {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} {line}\n")


def save(root, note):
    cps = all_cps(root)
    n = (cps[-1][0] + 1) if cps else 1
    slug = re.sub(r"[^a-z0-9]+", "-", note.lower()).strip("-")[:40] or "checkpoint"
    dest = os.path.join(cp_dir(root), f"{n}-{slug}")
    files = {}
    for rel, full in tracked(root):
        target = os.path.join(dest, "files", rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(full, target)
        files[rel] = digest(full)
    json.dump({"n": n, "note": note, "at": datetime.datetime.now().isoformat(timespec="seconds"), "files": files},
              open(os.path.join(dest, "manifest.json"), "w"), indent=1)
    log(root, f"checkpoint {n}: {note} ({len(files)} files)")
    return {"saved": n, "note": note, "files": len(files)}


def load(root, n):
    for k, name in all_cps(root):
        if k == n:
            return os.path.join(cp_dir(root), name), json.load(open(os.path.join(cp_dir(root), name, "manifest.json")))
    raise SystemExit(json.dumps({"error": f"no checkpoint {n}"}))


def diff(root, n):
    _, man = load(root, n)
    now = {rel: digest(full) for rel, full in tracked(root)}
    old = man["files"]
    return {"since": n, "note": man["note"],
            "added": sorted(set(now) - set(old)), "removed": sorted(set(old) - set(now)),
            "changed": sorted(k for k in set(now) & set(old) if now[k] != old[k])}


def restore(root, n):
    path, man = load(root, n)
    before = save(root, f"before restoring {n}")["saved"]
    current = {rel for rel, _ in tracked(root)}
    for rel in current - set(man["files"]):
        os.remove(os.path.join(root, rel))                 # files added after checkpoint n (kept in the safety save)
    for rel in man["files"]:
        target = os.path.join(root, rel)
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        shutil.copy2(os.path.join(path, "files", rel), target)
    log(root, f"restored checkpoint {n} ({man['note']}); previous state kept as checkpoint {before}")
    return {"restored": n, "safety_checkpoint": before, "files": len(man["files"])}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", default=".")
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("save").add_argument("note")
    s.add_parser("list")
    s.add_parser("diff").add_argument("n", type=int)
    s.add_parser("restore").add_argument("n", type=int)
    a = p.parse_args()
    root = os.path.abspath(a.root)
    if a.cmd == "save":
        out = save(root, a.note)
    elif a.cmd == "list":
        out = [{"n": k, "name": name, "note": json.load(open(os.path.join(cp_dir(root), name, "manifest.json")))["note"]} for k, name in all_cps(root)]
    elif a.cmd == "diff":
        out = diff(root, a.n)
    else:
        out = restore(root, a.n)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
