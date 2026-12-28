#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_benchmarks as rb

START = rb.START_MARKER
END = rb.END_MARKER
EMPTY = rb.EMPTY_BODY


def make_record(
    tag,
    date,
    *,
    btree_ms,
    tree_ms,
    btree_kib,
    tree_kib,
    failed=0,
    label="CI runner",
):
    def stats(values):
        return {"median": values[0], "min": values[1], "max": values[2]}

    return {
        "schema": 1,
        "tag": tag,
        "date": date,
        "label": label,
        "environment": {"platform": "Linux-test", "cpu_count": 2},
        "fixture": {"wide_files": 2000, "mixed_files": 2000, "mixed_dirs": 80},
        "runs": 3,
        "correctness": {"flag_cases": 19, "deep_probes": 3, "failed": failed},
        "speed": [
            {
                "case": "default",
                "args": [],
                "btree_ms": stats(btree_ms),
                "tree_ms": stats(tree_ms),
            },
            {
                "case": "permissions",
                "args": ["-p"],
                "btree_ms": stats(btree_ms),
                "tree_ms": stats(tree_ms),
            },
        ],
        "memory_kib": {
            "btree": stats(btree_kib),
            "tree": stats(tree_kib),
        },
    }


def expect_error(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {label}")


def test_empty_placeholder():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        results = tmp_path / "benchmarks"
        results.mkdir()
        md = tmp_path / "BENCHMARKS.md"
        original = f"# Benchmarks\n\nbefore\n{START}\nold\n{END}\nafter\n"
        md.write_text(original, encoding="utf-8")
        assert rb.update_file(results, md) is True
        expected = f"# Benchmarks\n\nbefore\n{START}\n{EMPTY}\n{END}\nafter\n"
        actual = md.read_text(encoding="utf-8")
        assert actual == expected, f"empty placeholder mismatch: {actual!r}"


def test_two_releases():
    v012 = make_record(
        "v0.1.2",
        "2026-12-23",
        btree_ms=(20.7, 18.0, 24.1),
        tree_ms=(107.0, 102.2, 108.4),
        btree_kib=(8192, 7680, 8704),
        tree_kib=(8704, 8192, 9216),
        failed=0,
        label="GitHub Actions ubuntu-latest, release build",
    )
    v0110 = make_record(
        "v0.1.10",
        "2026-12-28",
        btree_ms=(50.0, 49.0, 51.0),
        tree_ms=(25.0, 24.0, 26.0),
        btree_kib=(10240, 9728, 10752),
        tree_kib=(11264, 10752, 11776),
        failed=2,
        label=None,
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        results = tmp_path / "benchmarks"
        results.mkdir()
        (results / "first-v0.1.2.json").write_text(json.dumps(v012), encoding="utf-8")
        (results / "second-v0.1.10.json").write_text(
            json.dumps(v0110), encoding="utf-8"
        )

        md = tmp_path / "BENCHMARKS.md"
        prefix = f"# Benchmarks\n\nKeep this intro.\n\n{START}\n"
        suffix = f"{END}\n\n## Tail\n\nKeep this tail.\n"
        md.write_text(prefix + "stale body\n" + suffix, encoding="utf-8")

        assert rb.update_file(results, md) is True
        text = md.read_text(encoding="utf-8")
        assert text.startswith(prefix)
        assert text.endswith(suffix)
        assert text.index("### v0.1.10 (2026-12-28)") < text.index(
            "### v0.1.2 (2026-12-23)"
        )

        assert (
            "GitHub Actions ubuntu-latest, release build, Linux-test, 2 vCPUs. "
            "Median of 3 interleaved runs per side on 2000 files; range in parentheses."
            in text
        )
        assert (
            "Linux-test, 2 vCPUs. Median of 3 interleaved runs per side on 2000 "
            "files; range in parentheses." in text
        )
        assert (
            "| default | 20.7 ms (18.0 to 24.1) | 107.0 ms (102.2 to 108.4) | "
            "5.2x faster |" in text
        )
        assert (
            "| `-p` | 20.7 ms (18.0 to 24.1) | 107.0 ms (102.2 to 108.4) | "
            "5.2x faster |" in text
        )
        assert (
            "| default | 50.0 ms (49.0 to 51.0) | 25.0 ms (24.0 to 26.0) | "
            "2.0x slower |" in text
        )
        assert "| btree | 8.0 MiB (7.5 to 8.5) |" in text
        assert "| GNU tree | 8.5 MiB (8.0 to 9.0) |" in text
        assert "| btree | 10.0 MiB (9.5 to 10.5) |" in text
        assert "| GNU tree | 11.0 MiB (10.5 to 11.5) |" in text
        assert "Correctness: 19 flag cases and 3 deep probes passed." in text
        assert "Correctness: FAILED (2 problems)." in text
        assert "Correctness: FAILED (2 problems).\n\n### v0.1.2 (2026-12-23)" in text
        assert "Correctness: 19 flag cases and 3 deep probes passed.\n" + END in text
        assert "stale body" not in text

        assert rb.update_file(results, md) is False
        assert md.read_text(encoding="utf-8") == text


def test_missing_markers():
    cases = [
        f"# Benchmarks\n\n{END}\n",
        f"# Benchmarks\n\n{START}\n",
        "# Benchmarks\n",
        f"{START}\n{START}\n{END}\n",
        f"{START}\n{END}\n{END}\n",
        f"{END}\n{START}\n",
    ]
    for text in cases:
        expect_error(lambda text=text: rb.update_text(text, []), repr(text))


def test_invalid_results():
    with tempfile.TemporaryDirectory() as tmp:
        results = Path(tmp)
        (results / "bad.json").write_text("{", encoding="utf-8")
        expect_error(lambda: rb.load_results(results), "invalid JSON")
        (results / "bad.json").write_text(
            json.dumps({"schema": 2, "tag": "v1.0.0"}), encoding="utf-8"
        )
        expect_error(lambda: rb.load_results(results), "unsupported schema")


def main() -> int:
    test_empty_placeholder()
    test_two_releases()
    test_missing_markers()
    test_invalid_results()
    print("ok: render_benchmarks tests passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
