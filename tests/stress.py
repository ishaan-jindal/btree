#!/usr/bin/env python3
"""Stress btree against GNU tree and measure both.

Builds throwaway fixture trees, diffs btree against tree for a flag matrix,
times both on a wide tree, and probes deep recursion.

Usage:
    python3 tests/stress.py [--runs 7] [--wide 20000] [--mixed-files 20000] [--quick]
                            [--json-out PATH] [--tag TAG] [--date YYYY-MM-DD]
                            [--label TEXT]

Requires GNU tree on PATH and a built ./btree at the repository root.
"""

import argparse
import json
import os
import platform
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREE_ENV = {**os.environ, "LC_ALL": "C.UTF-8"}

CASES = [
    ("default", []),
    ("all", ["-a"]),
    ("level 2", ["-L", "2"]),
    ("dirs only", ["-d"]),
    ("pattern", ["-P", "*.txt"]),
    ("ignore", ["-I", "dir0001"]),
    ("reverse", ["-r"]),
    ("dirsfirst", ["--dirsfirst"]),
    ("classify", ["-F"]),
    ("permissions", ["-p"]),
    ("quote", ["-Q"]),
    ("size", ["-s"]),
    ("human", ["-h"]),
    ("si", ["--si"]),
    ("no indent", ["-i"]),
    ("ascii", ["--charset", "ascii"]),
    ("prune", ["--prune"]),
    ("filelimit", ["--filelimit", "500"]),
    ("full path", ["-f"]),
]

BENCH_CASES = [
    ("default", []),
    ("all", ["-a"]),
    ("size", ["-s"]),
    ("human", ["-h"]),
    ("level 1", ["-L", "1"]),
    ("dirs only", ["-d"]),
    ("permissions", ["-p"]),
    ("classify", ["-F"]),
    ("quote", ["-Q"]),
]

NBSP_AND_SIZE_PAD = re.compile(r"\[ *([^\[\]]*?) *\]")


def normalize(text: str) -> str:
    text = text.replace("\u00a0", " ")
    return NBSP_AND_SIZE_PAD.sub(lambda m: "[" + m.group(1) + "]", text)


def make_wide(root: Path, n: int) -> Path:
    d = root / "wide"
    d.mkdir()
    for i in range(n):
        (d / f"file{i:06}.txt").touch()
    return d


def make_deep(root: Path, n: int) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    p = root / "deep"
    p.mkdir()
    for _ in range(n):
        p = p / "d"
        p.mkdir()
    (p / "leaf.txt").touch()
    return p


def make_mixed(root: Path, dirs: int, files: int, seed: int = 7) -> Path:
    rng = random.Random(seed)
    base = root / "mixed"
    base.mkdir()
    made = [base]
    for i in range(dirs):
        parent = rng.choice(made)
        p = parent / f"dir{i:04}"
        p.mkdir()
        made.append(p)
    for i in range(files):
        parent = rng.choice(made)
        ext = rng.choice(["blood", "txt", "md", "json", "rs"])
        (parent / f"f{i:05}.{ext}").write_text("x" * rng.randrange(0, 200))
    for i in range(50):
        (base / f".hidden{i}").touch()
    (base / ".hidden_dir").mkdir()
    (base / "empty").mkdir()
    return base


def capture(cmd, cwd=None) -> tuple[str, int]:
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=TREE_ENV)
    return r.stdout, r.returncode


def correctness(btree: str, mixed: Path) -> int:
    print("correctness against GNU tree")
    bad = 0
    for name, args in CASES:
        b_out, b_rc = capture([btree, "--noreport", *args, str(mixed)])
        t_out, t_rc = capture(["tree", "--noreport", *args, str(mixed)], cwd=str(mixed))
        if b_rc != 0 or t_rc != 0:
            print(f"FAIL {name:<12} exit btree={b_rc} tree={t_rc}")
            bad += 1
            continue
        b = normalize(b_out).splitlines()
        t = normalize(t_out).splitlines()
        if b == t:
            print(f"ok   {name}")
        else:
            bad += 1
            print(f"FAIL {name}")
            for line in list(diff_lines(t, b))[:6]:
                print("     " + line)
    return bad


def diff_lines(a, b):
    import difflib

    return difflib.unified_diff(a, b, "tree", "btree", lineterm="")


def time_once(cmd) -> float:
    t0 = time.perf_counter()
    p = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=TREE_ENV
    )
    _, status, _ = os.wait4(p.pid, 0)
    elapsed = time.perf_counter() - t0
    p.returncode = os.waitstatus_to_exitcode(status)
    return elapsed


def stats_ms(samples: list[float]) -> dict:
    return {
        "median": round(statistics.median(samples) * 1000, 3),
        "min": round(min(samples) * 1000, 3),
        "max": round(max(samples) * 1000, 3),
    }


def stats_kib(samples: list[int]) -> dict:
    return {
        "median": round(float(statistics.median(samples)), 3),
        "min": round(float(min(samples)), 3),
        "max": round(float(max(samples)), 3),
    }


def bench(btree: str, wide: Path, runs: int) -> list[dict]:
    print(f"\nwall time on {wide} ({runs} runs per side, interleaved)")
    print(f"{'case':<10} {'btree':>12} {'tree':>12} {'ratio':>7}")
    rows = []
    for name, args in BENCH_CASES:
        b_cmd = [btree, "--noreport", *args, str(wide)]
        t_cmd = ["tree", "--noreport", *args, str(wide)]
        time_once(b_cmd)
        time_once(t_cmd)
        b_times, t_times = [], []
        for i in range(runs):
            order = [(b_cmd, b_times), (t_cmd, t_times)]
            if i % 2:
                order.reverse()
            for cmd, times in order:
                times.append(time_once(cmd))
        bm, tm = statistics.median(b_times), statistics.median(t_times)
        print(f"{name:<10} {bm * 1000:>9.1f} ms {tm * 1000:>9.1f} ms {bm / tm:>6.2f}x")
        print(
            f"{'':<10} range {min(b_times) * 1000:.1f}-{max(b_times) * 1000:.1f} ms"
            f"      range {min(t_times) * 1000:.1f}-{max(t_times) * 1000:.1f} ms"
        )
        rows.append(
            {
                "case": name,
                "args": list(args),
                "btree_ms": stats_ms(b_times),
                "tree_ms": stats_ms(t_times),
            }
        )
    return rows


def peak_rss_once(cmd) -> int:
    p = subprocess.Popen(
        cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=TREE_ENV
    )
    peak = 0
    while p.poll() is None:
        try:
            with open(f"/proc/{p.pid}/status") as f:
                for line in f:
                    if line.startswith("VmHWM:"):
                        peak = max(peak, int(line.split()[1]))
                        break
        except (FileNotFoundError, ProcessLookupError):
            break
        time.sleep(0.0005)
    p.wait()
    return peak


def memory(btree: str, wide: Path, runs: int = 3) -> dict:
    b_cmd = [btree, "--noreport", str(wide)]
    t_cmd = ["tree", "--noreport", str(wide)]
    print(f"\npeak RSS on {wide} ({runs} runs)")
    stats = {}
    for label, cmd in (("btree", b_cmd), ("tree", t_cmd)):
        vals = [peak_rss_once(cmd) for _ in range(runs)]
        print(
            f"  {label:<6} {statistics.median(vals) / 1024:>7.1f} MiB   range {min(vals) / 1024:.1f}-{max(vals) / 1024:.1f}"
        )
        stats[label] = stats_kib(vals)
    return stats


def deep_probe(btree: str, root: Path, depths: list[int]) -> int:
    print("\ndeep recursion")
    bad = 0
    for depth in depths:
        p = make_deep(root / f"deep{depth}", depth)
        for label, cmd in (
            ("btree", [btree, "--noreport", str(p)]),
            ("tree", ["tree", "--noreport", str(p)]),
        ):
            try:
                r = subprocess.run(cmd, capture_output=True, timeout=60)
                state = "ok" if r.returncode == 0 else f"exit {r.returncode}"
            except subprocess.TimeoutExpired:
                state = "timeout"
            print(f"  depth {depth:<5} {label:<5} {state}")
            if label == "btree" and state != "ok":
                bad += 1
        shutil.rmtree(root / f"deep{depth}")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=7)
    ap.add_argument("--wide", type=int, default=20000)
    ap.add_argument("--mixed-files", type=int, default=20000)
    ap.add_argument("--mixed-dirs", type=int, default=800)
    ap.add_argument("--quick", action="store_true", help="smaller fixtures, three runs")
    ap.add_argument("--json-out", type=Path, help="write machine-readable results here")
    ap.add_argument("--tag", help="release tag recorded in JSON")
    ap.add_argument("--date", help="date recorded in JSON (YYYY-MM-DD)")
    ap.add_argument("--label", help="environment label recorded in JSON")
    args = ap.parse_args()
    if args.quick:
        args.runs, args.wide, args.mixed_files, args.mixed_dirs = 3, 2000, 2000, 80

    btree = str(ROOT / "btree")
    if not os.access(btree, os.X_OK):
        print(
            f"error: {btree} is not built. Run: blood build btree.main -o btree",
            file=sys.stderr,
        )
        return 2
    if not shutil.which("tree"):
        print("error: GNU tree is not installed", file=sys.stderr)
        return 2

    home = Path(tempfile.mkdtemp(prefix="btree-stress-"))
    try:
        mixed = make_mixed(home, args.mixed_dirs, args.mixed_files)
        wide = make_wide(home, args.wide)
        total_bad = correctness(btree, mixed)
        speed = bench(btree, wide, args.runs)
        memory_kib = memory(btree, wide)
        depths = [500, 1000, 1500]
        total_bad += deep_probe(btree, home, depths)
        print(f"\n{'FAIL' if total_bad else 'PASS'}: {total_bad} problem(s)")
        if args.json_out:
            result = {
                "schema": 1,
                "tag": args.tag,
                "date": args.date,
                "label": args.label,
                "environment": {
                    "platform": platform.platform(),
                    "cpu_count": os.cpu_count(),
                },
                "fixture": {
                    "wide_files": args.wide,
                    "mixed_files": args.mixed_files,
                    "mixed_dirs": args.mixed_dirs,
                },
                "runs": args.runs,
                "correctness": {
                    "flag_cases": len(CASES),
                    "deep_probes": len(depths),
                    "failed": total_bad,
                },
                "speed": speed,
                "memory_kib": memory_kib,
            }
            args.json_out.parent.mkdir(parents=True, exist_ok=True)
            with args.json_out.open("w", encoding="utf-8") as f:
                json.dump(result, f, indent=2)
                f.write("\n")
        return 1 if total_bad else 0
    finally:
        shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
