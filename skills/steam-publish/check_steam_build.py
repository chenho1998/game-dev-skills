#!/usr/bin/env python3
"""Check SteamPipe build scripts and the content they upload, before running steamcmd. No login,
no network, Python 3.8+ standard library only.

    python check_steam_build.py scripts/app_build_1234560.vdf [--platform windows]

Reads the app build script (and any depot scripts it points to), resolves ContentRoot and each
FileMapping, and reports: what each depot would upload (file count, size, largest files), files
that usually shouldn't ship (debug symbols, editor folders, OS junk, source control, secrets),
an executable for the platform, depot ids that don't follow the app id, SetLive on the default
branch, and paths that don't exist. Exit 0 = ready, 1 = problems, 2 = can't read the script.
"""
import argparse, fnmatch, json, os, re, sys

# SteamPipe scripts don't use backslash escapes ("..\output\" is a path), so a quote always ends a string.
TOKEN = re.compile(r'"([^"]*)"|([{}])|(//[^\n]*)|([^\s{}"]+)')


def parse_vdf(text):
    """Valve KeyValues text -> nested dict (keys case-insensitive, lower-cased; repeated keys become lists)."""
    stack, cur, key = [], {}, None
    for m in TOKEN.finditer(text):
        s, brace, comment, bare = m.groups()
        if comment:
            continue
        if brace == "{":
            new = {}
            add(cur, key, new); stack.append(cur); cur, key = new, None
        elif brace == "}":
            if not stack:
                raise ValueError("unbalanced }")
            cur, key = stack.pop(), None
        else:
            val = s if s is not None else bare
            if key is None:
                key = val
            else:
                add(cur, key, val); key = None
    if stack:
        raise ValueError("missing }")
    return cur


def add(d, k, v):
    k = k.lower()
    if k in d:
        d[k] = d[k] if isinstance(d[k], list) else [d[k]]
        d[k].append(v)
    else:
        d[k] = v


def as_list(v):
    return v if isinstance(v, list) else ([] if v is None else [v])


def norm(p):
    return p.replace("\\", "/")


JUNK = ["*.pdb", "*.mdb", "*.dSYM", "*.ilk", "*.map", "*_BurstDebugInformation_DoNotShip*", "*_BackUpThisFolder_ButDontShipItWithYourGame*",
        ".DS_Store", "Thumbs.db", "desktop.ini", ".git*", ".svn", "*.psd", "*.blend", "*.blend1", "*.log", "*.tmp",
        "steam_appid.txt", ".env", "*.pem", "*.key", "config.vdf", "*.vdf"]
EXE = {"windows": ["*.exe"], "linux": ["*.x86_64", "*.sh", "*"], "macos": ["*.app/Contents/MacOS/*"]}


def walk(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in (".git", ".svn")]
        for f in files:
            full = os.path.join(d, f)
            yield norm(os.path.relpath(full, root)), os.path.getsize(full)
        for x in list(dirs):
            if x.endswith(".dSYM") or x.endswith("_DoNotShip") or "DontShip" in x:
                yield norm(os.path.relpath(os.path.join(d, x), root)) + "/", 0


def matches(rel, pattern):
    pattern = norm(pattern)
    return fnmatch.fnmatch(rel, pattern) or fnmatch.fnmatch(os.path.basename(rel.rstrip("/")), pattern)


def depot_files(content_root, depot):
    files = {}
    for fm in as_list(depot.get("filemapping")):
        local = norm(fm.get("localpath", "*"))
        recursive = str(fm.get("recursive", "0")) == "1"
        base_dir, pat = os.path.split(local)
        src = os.path.join(content_root, base_dir)
        if not os.path.isdir(src):
            files.setdefault("__missing__", []).append(local)
            continue
        for rel, size in walk(src):
            if not recursive and "/" in rel.rstrip("/"):
                continue
            if fnmatch.fnmatch(os.path.basename(rel.rstrip("/")), pat or "*") or pat == "*":
                files[norm(os.path.join(base_dir, rel))] = size
    excl = as_list(depot.get("fileexclusion"))
    missing = files.pop("__missing__", [])
    kept = {f: s for f, s in files.items() if not any(matches(f, e) for e in excl)}
    return kept, excl, missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("script"); ap.add_argument("--platform", choices=["windows", "linux", "macos"])
    a = ap.parse_args()
    try:
        app = parse_vdf(open(a.script, encoding="utf-8-sig").read()).get("appbuild")
        if not isinstance(app, dict):
            raise ValueError('no "AppBuild" block')
    except (OSError, ValueError) as e:
        print(json.dumps({"error": str(e), "pass": False})); sys.exit(2)
    here = os.path.dirname(os.path.abspath(a.script))
    problems, warnings, depots_out = [], [], []
    appid = str(app.get("appid", ""))
    if not appid.isdigit():
        problems.append("AppID missing or not a number")
    if str(app.get("setlive", "")).lower() == "default":
        problems.append('SetLive "default": Steam won\'t set the default branch live from a build; upload to a beta branch and promote it in Steamworks')
    if str(app.get("preview", "0")) == "1":
        warnings.append("Preview is 1: steamcmd will only list files, nothing is uploaded")
    root = os.path.normpath(os.path.join(here, norm(app.get("contentroot", ".")))) if app.get("contentroot") else here
    if not os.path.isdir(root):
        problems.append(f"ContentRoot not found: {root}")
    depots = app.get("depots") or {}
    if not depots:
        problems.append("no Depots")
    for depot_id, spec in depots.items():
        if isinstance(spec, str):                       # "1234561" "depot_build_1234561.vdf"
            path = os.path.join(here, norm(spec))
            try:
                spec = parse_vdf(open(path, encoding="utf-8-sig").read()).get("depotbuild", {})
            except (OSError, ValueError) as e:
                problems.append(f"depot {depot_id}: can't read {spec}: {e}"); continue
            droot = os.path.normpath(os.path.join(here, norm(spec.get("contentroot")))) if spec.get("contentroot") else root
        else:
            droot = root
        d = {"depot": depot_id}
        if appid.isdigit() and depot_id.isdigit() and not (0 < int(depot_id) - int(appid) < 100):
            warnings.append(f"depot {depot_id} isn't just after app {appid}: check it belongs to this app")
        if not os.path.isdir(droot):
            problems.append(f"depot {depot_id}: content root not found: {droot}"); continue
        files, excl, missing = depot_files(droot, spec)
        for m in missing:
            problems.append(f"depot {depot_id}: LocalPath folder not found: {m}")
        if not files:
            problems.append(f"depot {depot_id}: no files would be uploaded")
        junk = sorted(f for f in files if any(matches(f, j) for j in JUNK))
        if junk:
            problems.append(f"depot {depot_id}: {len(junk)} file(s) that usually shouldn't ship (add FileExclusion): {junk[:8]}")
        if a.platform:
            pats = EXE[a.platform]
            exes = [f for f in files if any(fnmatch.fnmatch(f, p) for p in pats[:-1] or pats)] if a.platform != "linux" else \
                   [f for f in files if f.endswith((".x86_64", ".sh")) or "." not in os.path.basename(f)]
            d["executables"] = exes[:5]
            if not exes:
                problems.append(f"depot {depot_id}: no {a.platform} executable found")
        total = sum(files.values())
        real = {f: sz for f, sz in files.items() if not f.endswith("/")}   # folder markers only feed the junk check
        d.update({"content_root": droot, "files": len(real), "mb": round(total / 1048576, 2), "exclusions": excl,
                  "largest": [{"file": f, "mb": round(sz / 1048576, 2)} for f, sz in sorted(real.items(), key=lambda kv: -kv[1])[:3]]})
        depots_out.append(d)
    out = {"script": a.script, "appid": appid, "desc": app.get("desc"), "setlive": app.get("setlive"), "depots": depots_out,
           "problems": problems, "warnings": warnings, "pass": not problems}
    print(json.dumps(out, indent=1)); sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
