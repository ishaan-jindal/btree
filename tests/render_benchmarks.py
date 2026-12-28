#!/usr/bin/env python3
"""Render release benchmark results into BENCHMARKS.md.

Reads every benchmarks/*.json record and replaces the text between the
release-benchmarks markers in BENCHMARKS.md. Text outside the markers is left
untouched, and repeated runs with the same inputs produce the same file.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START_MARKER = "<!-- release-benchmarks:start -->"
END_MARKER = "<!-- release-benchmarks:end -->"
EMPTY_BODY = "_No release benchmarks recorded yet._"


def version_key(tag: str) -> tuple:
    return tuple(
        (0, int(part)) if part.isdigit() else (1, part)
        for part in re.findall(r"\d+|\D+", tag)
    )


def load_results(results_dir: Path) -> list[dict]:
    records = []
    if results_dir.is_dir():
        for path in sorted(results_dir.glob("*.json")):
            try:
                with path.open(encoding="utf-8") as f:
                    data = json.load(f)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}: invalid JSON: {exc}") from exc
            if not isinstance(data, dict) or data.get("schema") != 1:
                found = (
                    data.get("schema")
                    if isinstance(data, dict)
                    else type(data).__name__
                )
                raise ValueError(f"{path}: unsupported schema {found!r}, expected 1")
            tag = data.get("tag")
            if not isinstance(tag, str) or not tag:
                raise ValueError(f"{path}: missing tag")
            records.append(data)
    records.sort(key=lambda record: version_key(record["tag"]), reverse=True)
    return records


def fmt_ms(stats: dict) -> str:
    return f"{stats['median']:.1f} ms ({stats['min']:.1f} to {stats['max']:.1f})"


def fmt_mib(stats: dict) -> str:
    return (
        f"{stats['median'] / 1024:.1f} MiB "
        f"({stats['min'] / 1024:.1f} to {stats['max'] / 1024:.1f})"
    )


def fmt_speedup(btree_stats: dict, tree_stats: dict) -> str:
    bm = btree_stats["median"]
    tm = tree_stats["median"]
    if tm >= bm:
        return f"{tm / bm:.1f}x faster"
    return f"{bm / tm:.1f}x slower"


def fmt_case(row: dict) -> str:
    args = row.get("args") or []
    return f"`{' '.join(args)}`" if args else "default"


def render_release(record: dict) -> str:
    tag = record["tag"]
    date = record.get("date")
    heading = f"### {tag} ({date})" if date else f"### {tag}"

    env = record["environment"]
    fixture = record["fixture"]
    meta_parts = []
    if record.get("label"):
        meta_parts.append(str(record["label"]))
    meta_parts.append(str(env["platform"]))
    meta_parts.append(f"{env['cpu_count']} vCPUs")
    meta = (
        ", ".join(meta_parts)
        + f". Median of {record['runs']} interleaved runs per side on "
        + f"{fixture['wide_files']} files; range in parentheses."
    )

    lines = [
        heading,
        "",
        meta,
        "",
        "| Case | btree | GNU tree | Speedup |",
        "|---|---:|---:|---:|",
    ]
    for row in record["speed"]:
        lines.append(
            f"| {fmt_case(row)} | {fmt_ms(row['btree_ms'])} | "
            f"{fmt_ms(row['tree_ms'])} | {fmt_speedup(row['btree_ms'], row['tree_ms'])} |"
        )

    mem = record["memory_kib"]
    lines.extend(
        [
            "",
            "| Tool | Peak RSS |",
            "|---|---:|",
            f"| btree | {fmt_mib(mem['btree'])} |",
            f"| GNU tree | {fmt_mib(mem['tree'])} |",
        ]
    )

    correctness = record["correctness"]
    failed = correctness["failed"]
    if failed:
        correctness_line = f"Correctness: FAILED ({failed} problems)."
    else:
        correctness_line = (
            f"Correctness: {correctness['flag_cases']} flag cases and "
            f"{correctness['deep_probes']} deep probes passed."
        )
    lines.extend(["", correctness_line])
    return "\n".join(lines)


def render_body(records: list[dict]) -> str:
    if not records:
        return EMPTY_BODY + "\n"
    return "\n\n".join(render_release(record) for record in records) + "\n"


def update_text(text: str, records: list[dict]) -> str:
    lines = text.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == START_MARKER]
    ends = [i for i, line in enumerate(lines) if line.rstrip("\r\n") == END_MARKER]
    if len(starts) != 1:
        raise ValueError(
            f"expected exactly one {START_MARKER} line, found {len(starts)}"
        )
    if len(ends) != 1:
        raise ValueError(f"expected exactly one {END_MARKER} line, found {len(ends)}")
    start, end = starts[0], ends[0]
    if end <= start:
        raise ValueError(f"{END_MARKER} must come after {START_MARKER}")
    return "".join(lines[: start + 1]) + render_body(records) + "".join(lines[end:])


def update_file(results_dir: Path, markdown_file: Path) -> bool:
    results_dir = Path(results_dir)
    markdown_file = Path(markdown_file)
    records = load_results(results_dir)
    with markdown_file.open("r", encoding="utf-8", newline="") as f:
        original = f.read()
    updated = update_text(original, records)
    if updated == original:
        return False
    tmp = markdown_file.with_name(f".{markdown_file.name}.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        f.write(updated)
    os.replace(tmp, markdown_file)
    return True


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Render release benchmark JSON into BENCHMARKS.md"
    )
    ap.add_argument("--results-dir", type=Path, default=ROOT / "benchmarks")
    ap.add_argument("--file", type=Path, default=ROOT / "BENCHMARKS.md")
    args = ap.parse_args(argv)
    try:
        update_file(args.results_dir, args.file)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
