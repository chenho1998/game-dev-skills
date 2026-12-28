#!/usr/bin/env python3
"""Checks for a Unity project that an agent can run without opening the Editor.

    python unity_check.py results editmode.xml [playmode.xml ...]   read Unity's NUnit test results
    python unity_check.py project <project folder>                  sanity-check the project files

Prints JSON. Exit 0 = fine, 1 = problems found, 2 = bad input. Python 3.8+, no packages.
"""
import json, os, re, sys
import xml.etree.ElementTree as ET


def read_results(paths):
    files, failures, problems = [], [], []
    for p in paths:
        try:
            root = ET.parse(p).getroot()
        except (OSError, ET.ParseError) as e:
            problems.append({"file": p, "problem": f"can't read: {e}"})
            continue
        cases = root.iter("test-case")
        counts = {"passed": 0, "failed": 0, "skipped": 0, "inconclusive": 0}
        for c in cases:
            res = (c.get("result") or "").lower()
            key = res if res in counts else ("failed" if res.startswith("fail") or res == "error" else "skipped")
            counts[key] += 1
            if key == "failed":
                msg = c.findtext("failure/message") or c.findtext("reason/message") or ""
                where = ""
                stack = c.findtext("failure/stack-trace") or ""
                m = re.search(r"\(at ([^)]+:\d+)\)", stack) or re.search(r"in (\S+\.cs:line \d+)", stack)
                if m:
                    where = m.group(1)
                failures.append({"file": os.path.basename(p), "test": c.get("fullname") or c.get("name"),
                                 "message": msg.strip()[:400], "at": where})
        total = sum(counts.values())
        files.append({"file": p, "total": total, **counts, "duration_s": float(root.get("duration") or 0)})
        if total == 0:
            problems.append({"file": p, "problem": "no tests ran (check the test assembly and filter)"})
    ok = not failures and not problems
    return {"files": files, "failures": failures, "problems": problems, "pass": ok}


def read_project(root):
    problems, warnings, info = [], [], {}
    vfile = os.path.join(root, "ProjectSettings", "ProjectVersion.txt")
    if not os.path.isfile(vfile):
        return {"problems": [{"problem": "not a Unity project (no ProjectSettings/ProjectVersion.txt)"}], "pass": False}, 2
    m = re.search(r"m_EditorVersion:\s*(\S+)", open(vfile, encoding="utf-8", errors="replace").read())
    info["editor_version"] = m.group(1) if m else None

    manifest = os.path.join(root, "Packages", "manifest.json")
    try:
        deps = json.load(open(manifest, encoding="utf-8")).get("dependencies", {})
        info["packages"] = len(deps)
        for name, ver in deps.items():
            if ver.startswith("file:") and not os.path.exists(os.path.normpath(os.path.join(root, "Packages", ver[5:]))):
                problems.append({"problem": "local package path missing", "package": name, "path": ver})
            if ver.startswith(("http", "git")) and "#" not in ver:
                warnings.append({"warning": "git package without a pinned tag or commit", "package": name})
        info["has_test_framework"] = "com.unity.test-framework" in deps
        info["has_input_system"] = "com.unity.inputsystem" in deps
    except (OSError, ValueError) as e:
        problems.append({"problem": f"Packages/manifest.json unreadable: {e}"})

    assets = os.path.join(root, "Assets")
    missing_meta, orphan_meta, asmdefs, test_asmdefs = [], [], [], []
    for d, dirs, fs in os.walk(assets):
        dirs[:] = [x for x in dirs if not x.startswith(".") and not x.endswith("~")]
        names = set(fs) | set(dirs)
        for n in list(fs) + list(dirs):
            if n.startswith(".") or n.endswith("~"):
                continue
            full = os.path.join(d, n)
            rel = os.path.relpath(full, root)
            if n.endswith(".meta"):
                if n[:-5] not in names:
                    orphan_meta.append(rel)
                continue
            if n + ".meta" not in names:
                missing_meta.append(rel)
            if n.endswith(".asmdef"):
                asmdefs.append(rel)
                try:
                    a = json.load(open(full, encoding="utf-8-sig"))
                    refs = " ".join(a.get("references", [])) + " " + " ".join(a.get("precompiledReferences", []))
                    if "TestRunner" in refs or "nunit" in refs.lower() or "UNITY_INCLUDE_TESTS" in a.get("defineConstraints", []):
                        test_asmdefs.append(rel)
                except ValueError:
                    problems.append({"problem": "asmdef is not valid JSON", "file": rel})
    if missing_meta:
        problems.append({"problem": "files without .meta (open the Editor once to import, then commit the .meta files)",
                         "count": len(missing_meta), "examples": missing_meta[:10]})
    if orphan_meta:
        warnings.append({"warning": ".meta files whose asset is gone", "count": len(orphan_meta), "examples": orphan_meta[:10]})
    info["asmdefs"] = len(asmdefs)
    info["test_asmdefs"] = test_asmdefs
    if not test_asmdefs:
        warnings.append({"warning": "no test assembly found; batch-mode tests will report 0 tests"})
    return {"project": os.path.abspath(root), **info, "problems": problems, "warnings": warnings,
            "pass": not problems}, (0 if not problems else 1)


def main(argv):
    if len(argv) < 2 or argv[0] not in ("results", "project"):
        print(__doc__, file=sys.stderr)
        return 2
    if argv[0] == "results":
        out = read_results(argv[1:])
        code = 0 if out["pass"] else 1
    else:
        out, code = read_project(argv[1])
    print(json.dumps(out, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
