#!/usr/bin/env python3
"""Check an HTML5 game build (folder or .zip) before uploading to itch.io or another web portal.
Python 3.8+, standard library only.

    python check_web_build.py dist/            or   python check_web_build.py game.zip

Checks: index.html at the top level (not inside a sub-folder), asset URLs that start with "/" (they
break when the game is served from a sub-path, as on itch.io), references whose letter case doesn't
match the file on disk (works on Windows/macOS, 404s on the server), referenced files that don't
exist, source maps and other files you may not want public, and total size / largest files.
Exit 0 = fine, 1 = problems, 2 = can't read the input.
"""
import json, os, re, sys, zipfile

TEXT = (".html", ".htm", ".js", ".mjs", ".css", ".json")
REF = re.compile(r"""(?:src|href)\s*=\s*["']([^"'#?]+)|url\(\s*["']?([^"')#?]+)|["'`]((?:\.{0,2}/)?(?:assets|static|audio|img|images|models|sounds|fonts|sprites)/[^"'`#?\s]+)""", re.I)
SKIP = ("http:", "https:", "data:", "blob:", "mailto:", "javascript:", "//")
PRIVATE = (".map", ".env", ".git", ".DS_Store", "Thumbs.db", ".psd", ".blend", ".ts")


def files_of(src):
    if os.path.isdir(src):
        out = {}
        for d, dirs, fs in os.walk(src):
            dirs[:] = [x for x in dirs if x != ".git"]
            for f in fs:
                full = os.path.join(d, f)
                out[os.path.relpath(full, src).replace("\\", "/")] = (os.path.getsize(full), lambda full=full: open(full, "rb").read())
        return out
    z = zipfile.ZipFile(src)
    return {i.filename: (i.file_size, lambda n=i.filename: z.read(n)) for i in z.infolist() if not i.is_dir()}


def main():
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr); sys.exit(2)
    try:
        files = files_of(sys.argv[1])
    except (OSError, zipfile.BadZipFile) as e:
        print(json.dumps({"error": str(e), "pass": False})); sys.exit(2)
    problems, warnings = [], []
    lower = {f.lower(): f for f in files}
    if "index.html" not in files:
        nested = [f for f in files if f.endswith("/index.html")]
        problems.append("no index.html at the top level" + (f" (found {nested[0]}: zip the folder's contents, not the folder)" if nested else ""))
    absolute, case, missing = set(), set(), set()
    for name, (size, read) in files.items():
        if not name.lower().endswith(TEXT) or size > 20_000_000:
            continue
        text = read().decode("utf-8", "replace")
        base = os.path.dirname(name)
        for m in REF.finditer(text):
            ref = next(g for g in m.groups() if g)
            if ref.startswith(SKIP) or "${" in ref or "{" in ref or len(ref) > 200:
                continue
            if ref.startswith("/"):
                absolute.add(f"{name}: {ref}")
                continue
            target = os.path.normpath(os.path.join(base if name.lower().endswith((".html", ".htm", ".css")) else "", ref)).replace("\\", "/")
            if target in files:
                continue
            if target.lower() in lower:
                case.add(f"{name}: '{ref}' vs file '{lower[target.lower()]}'")
            elif "." in os.path.basename(target) and name.lower().endswith((".html", ".htm", ".css")):
                missing.add(f"{name}: {ref}")
    if absolute:
        problems.append({"absolute_urls (use relative paths, e.g. Vite base: './')": sorted(absolute)[:10]})
    if case:
        problems.append({"case_mismatch": sorted(case)[:10]})
    if missing:
        warnings.append({"referenced_but_missing": sorted(missing)[:10]})
    private = sorted(f for f in files if any(f.endswith(p) or f"/{p}" in f or f.startswith(p) for p in PRIVATE))
    if private:
        warnings.append({"files_you_may_not_want_public": private[:10]})
    total = sum(s for s, _ in files.values())
    out = {"input": sys.argv[1], "files": len(files), "mb": round(total / 1048576, 2),
           "largest": [{"file": f, "mb": round(s / 1048576, 2)} for f, (s, _) in sorted(files.items(), key=lambda kv: -kv[1][0])[:5]],
           "problems": problems, "warnings": warnings, "pass": not problems}
    print(json.dumps(out, indent=1)); sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
