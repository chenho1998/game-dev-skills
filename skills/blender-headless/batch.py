"""Run one bpy script on every .blend (or .glb/.gltf/.fbx) in a folder, one fresh process per file,
and collect each run's JSON into one report. Plain Python, no bpy needed for this runner.

    python batch.py SCRIPT.py FOLDER [--pattern "*.blend"] [--python PATH | --blender PATH] [--out report.json] [-- script args]

--python: an interpreter that can `import bpy` (default: this one). --blender: a Blender binary
instead (runs `blender -b --factory-startup -P SCRIPT --python-exit-code 1 -- --blend FILE ...`).
For .blend files the runner passes --blend FILE; for other formats it passes --import FILE, which
the script must accept. The last JSON object printed by each run is kept. Exit 1 if any run failed
or reported "pass": false.
"""
import argparse, glob, json, os, subprocess, sys


def last_json(text):
    """The last complete top-level JSON object in a process's output, or None."""
    end = text.rfind("}")
    while end != -1:
        depth = 0
        for i in range(end, -1, -1):
            if text[i] == "}":
                depth += 1
            elif text[i] == "{":
                depth -= 1
                if depth == 0:
                    try:
                        return json.loads(text[i:end + 1])
                    except ValueError:
                        break
        end = text.rfind("}", 0, end)
    return None


def main():
    argv = sys.argv[1:]
    extra = []
    if "--" in argv:
        i = argv.index("--"); extra = argv[i + 1:]; argv = argv[:i]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script"); p.add_argument("folder")
    p.add_argument("--pattern", default="*.blend")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--python", default=sys.executable)
    g.add_argument("--blender")
    p.add_argument("--out", help="write the combined report here")
    p.add_argument("--timeout", type=int, default=600)
    a = p.parse_args(argv)

    files = sorted(glob.glob(os.path.join(a.folder, a.pattern)))
    if not files:
        print(json.dumps({"pass": False, "error": "no files matched"})); return 2
    script = os.path.abspath(a.script)
    results, failed = [], 0
    for f in files:
        f = os.path.abspath(f)
        flag = "--blend" if f.endswith(".blend") else "--import"
        if a.blender:
            cmd = [a.blender, "-b", "--factory-startup", "-P", script, "--python-exit-code", "1", "--", flag, f, *extra]
        else:
            cmd = [a.python, script, "--", flag, f, *extra]
        try:
            run = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout)
            data = last_json(run.stdout)
            ok = run.returncode == 0 and (data or {}).get("pass", True) is not False
            results.append({"file": f, "exit": run.returncode, "result": data,
                            "stderr_tail": run.stderr.strip().splitlines()[-3:] if not ok else []})
        except subprocess.TimeoutExpired:
            ok = False
            results.append({"file": f, "exit": None, "result": None, "stderr_tail": [f"timed out after {a.timeout}s"]})
        failed += 0 if ok else 1
        print(f"{'ok  ' if ok else 'FAIL'} {os.path.basename(f)}", file=sys.stderr)
    report = {"files": len(files), "failed": failed, "pass": failed == 0, "runs": results}
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(report, fh, indent=1)
    print(json.dumps({k: report[k] for k in ("files", "failed", "pass")}))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
