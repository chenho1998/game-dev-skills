#!/usr/bin/env python3
"""Check a game's docs folder so it stays useful to people and agents. Python 3.8+, no packages.

    python check_docs.py docs/ [--strict]

Looks for: docs/GDD.md and docs/ARCHITECTURE.md with their required sections, one design.md per
feature under docs/features/<name>/ with Rules, Numbers and Edge cases, decisions in docs/DECISIONS.md
written as dated rows, broken relative links, TODO/TBD left in docs, and the same number or rule
written in two places with different values (e.g. "max speed 12" here and "max speed 14" there).
Exit 1 on problems (--strict also fails on warnings).
"""
import json, os, re, sys

REQUIRED = {
    "GDD.md": ["Pitch", "Core loop", "Controls", "Goals and failure", "Progression", "Scope"],
    "ARCHITECTURE.md": ["Stack", "Structure", "Data and state", "Performance budget", "Testing", "Build and release"],
}
FEATURE = ["Rules", "Numbers", "Edge cases"]
LINK = re.compile(r"\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
NUMFACT = re.compile(r"\b((?:max|min|base|start(?:ing)?|default)\s+[a-z][a-z ]{2,30}?)\s*(?:=|:|is|of)?\s*(-?\d+(?:\.\d+)?)\s*([a-z%/]*)", re.I)


def headings(text):
    return [h.strip().lower() for h in re.findall(r"^#{1,6}\s+(.+)$", text, re.M)]


def has(hs, want):
    w = want.lower()
    return any(h == w or h.startswith(w) or w in h for h in hs)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    strict = "--strict" in sys.argv
    if len(args) != 1 or not os.path.isdir(args[0]):
        print(__doc__, file=sys.stderr); sys.exit(2)
    root = args[0]
    problems, warnings, facts = [], [], {}
    md = []
    for d, _, fs in os.walk(root):
        md += [os.path.join(d, f) for f in fs if f.endswith(".md")]
    for name, sections in REQUIRED.items():
        p = os.path.join(root, name)
        if not os.path.exists(p):
            problems.append(f"{name} missing")
            continue
        hs = headings(open(p, encoding="utf-8").read())
        lack = [s for s in sections if not has(hs, s)]
        if lack:
            problems.append(f"{name}: missing sections {lack}")
    feats = os.path.join(root, "features")
    if os.path.isdir(feats):
        for f in sorted(os.listdir(feats)):
            fd = os.path.join(feats, f)
            if not os.path.isdir(fd):
                continue
            dp = os.path.join(fd, "design.md")
            if not os.path.exists(dp):
                problems.append(f"features/{f}: no design.md")
                continue
            lack = [s for s in FEATURE if not has(headings(open(dp, encoding="utf-8").read()), s)]
            if lack:
                problems.append(f"features/{f}/design.md: missing {lack}")
    dec = os.path.join(root, "DECISIONS.md")
    if os.path.exists(dec):
        rows = [l for l in open(dec, encoding="utf-8").read().splitlines() if l.startswith("|") and not re.match(r"^\|\s*-", l)]
        bad = [r for r in rows[1:] if not re.match(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|", r)]
        if bad:
            warnings.append(f"DECISIONS.md: {len(bad)} row(s) without a YYYY-MM-DD date first")
    else:
        warnings.append("DECISIONS.md missing (one row per decision: date, decision, why, alternatives)")
    todo = 0
    for p in md:
        rel = os.path.relpath(p, root)
        text = open(p, encoding="utf-8").read()
        for target in LINK.findall(text):
            if re.match(r"^[a-z]+:", target):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(p), target))):
                problems.append(f"{rel}: broken link {target}")
        n = len(re.findall(r"\b(TODO|TBD|FIXME)\b", text))
        if n:
            todo += n
            warnings.append(f"{rel}: {n} TODO/TBD")
        for m in NUMFACT.finditer(text):
            key = re.sub(r"\s+", " ", m.group(1).lower()).strip()
            facts.setdefault(key, set()).add((m.group(2) + m.group(3).lower(), rel))
    for key, vals in sorted(facts.items()):
        values = {v for v, _ in vals}
        if len(values) > 1:
            problems.append(f'"{key}" has different values: ' + ", ".join(f"{v} in {f}" for v, f in sorted(vals)))
    out = {"docs": root, "files": len(md), "problems": problems, "warnings": warnings, "todo": todo,
           "pass": not problems and not (strict and warnings)}
    print(json.dumps(out, indent=1)); sys.exit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
