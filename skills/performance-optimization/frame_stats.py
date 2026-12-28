#!/usr/bin/env python3
"""Summarise frame times from a game run and compare runs. Python 3.8+, no packages.

    python frame_stats.py run.json [--target-fps 60] [--previous before.json] [--skip 2]

Input: a JSON list of frame times in milliseconds, a JSON object with "frames": [...], or a text/CSV
file with one number per line (the last number on each line is used, so "frame,ms" CSVs work).
--skip drops the first N seconds (loading, shader warm-up).

Reports average fps, median / 95th / 99th percentile frame time, "1% low" fps, hitches (frames over
2x the budget), whether hitches repeat at a steady interval (the usual sign of garbage collection
or a timer doing heavy work), and with --previous the change. Exit 1 if the 95th percentile is more than
10% over the frame budget or hitches are more than 0.5% of frames.
"""
import argparse, json, re, statistics, sys


def load(path):
    text = open(path, encoding="utf-8").read().strip()
    if text.startswith("[") or text.startswith("{"):
        data = json.loads(text)
        frames = data["frames"] if isinstance(data, dict) else data
    else:
        frames = []
        for line in text.splitlines():
            nums = re.findall(r"-?\d+(?:\.\d+)?", line)
            if nums:
                frames.append(float(nums[-1]))
    frames = [float(f) for f in frames if float(f) > 0]
    if len(frames) < 30:
        raise ValueError(f"{path}: only {len(frames)} frames; record at least a few seconds")
    return frames


def pct(sorted_vals, p):
    k = (len(sorted_vals) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def summarise(frames, target_fps, skip_s):
    t, start = 0.0, 0
    for i, f in enumerate(frames):
        if t >= skip_s * 1000:
            start = i
            break
        t += f
    frames = frames[start:]
    budget = 1000.0 / target_fps
    s = sorted(frames)
    total_s = sum(frames) / 1000
    worst1 = s[int(len(s) * 0.99):] or s[-1:]
    hitch_idx, clock, hitch_times = [], 0.0, []
    for i, f in enumerate(frames):
        if f > 2 * budget:
            hitch_idx.append(i)
            hitch_times.append(clock / 1000)
        clock += f
    periodic = None
    if len(hitch_times) >= 4:
        gaps = [b - a for a, b in zip(hitch_times, hitch_times[1:])]
        med = statistics.median(gaps)
        if med > 0.2 and statistics.pstdev(gaps) / med < 0.15:
            periodic = round(med, 2)
    return {
        "frames": len(frames), "seconds": round(total_s, 1), "budget_ms": round(budget, 2),
        "avg_fps": round(len(frames) / total_s, 1),
        "median_ms": round(pct(s, 0.5), 2), "p95_ms": round(pct(s, 0.95), 2), "p99_ms": round(pct(s, 0.99), 2),
        "worst_ms": round(s[-1], 2), "one_percent_low_fps": round(1000 / statistics.mean(worst1), 1),
        "over_budget_pct": round(100 * sum(f > budget * 1.05 for f in frames) / len(frames), 2),
        "hitches": len(hitch_idx), "hitch_pct": round(100 * len(hitch_idx) / len(frames), 2),
        "hitch_seconds": [round(x, 2) for x in hitch_times[:20]],
        "hitches_repeat_every_s": periodic,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run"); p.add_argument("--target-fps", type=float, default=60)
    p.add_argument("--previous"); p.add_argument("--skip", type=float, default=0)
    a = p.parse_args()
    try:
        cur = summarise(load(a.run), a.target_fps, a.skip)
        out = {"run": a.run, **cur}
        if a.previous:
            old = summarise(load(a.previous), a.target_fps, a.skip)
            out["change"] = {k: round(cur[k] - old[k], 2) for k in ("avg_fps", "median_ms", "p95_ms", "p99_ms", "hitches", "one_percent_low_fps")}
    except (OSError, ValueError, KeyError) as e:
        print(json.dumps({"error": str(e), "pass": False})); sys.exit(2)
    notes = []
    slack = cur["budget_ms"] * 1.1          # rAF / vsync timestamps jitter by a millisecond or so
    if cur["p95_ms"] > slack:
        notes.append("95th percentile is over budget: the game is slow, not just spiky. Find whether CPU or GPU is the limit.")
    if cur["hitch_pct"] > 0.5:
        notes.append("frequent hitches: look for allocations, loading, shader compiles or physics spikes on those frames")
    if cur["hitches_repeat_every_s"]:
        notes.append(f"hitches repeat about every {cur['hitches_repeat_every_s']} s: typical of garbage collection or a timer")
    out["notes"] = notes
    out["pass"] = cur["p95_ms"] <= slack and cur["hitch_pct"] <= 0.5
    print(json.dumps(out, indent=1))
    sys.exit(0 if out["pass"] else 1)


if __name__ == "__main__":
    main()
