# Benchmarks

Measured on 2026-12-23 on Arch Linux, 8-core x86-64, with the fixtures on
tmpfs. The machine was also running the agent session, so absolute times move
between runs. The ratios were stable.

## Method

`tests/stress.py` generates a 20,000-file directory and a mixed tree, then runs
btree and GNU tree 2.3.2 alternately, 7 runs per side, with output to
`/dev/null` under `LC_ALL=C.UTF-8`. Times are medians with the observed range.
Peak RSS is sampled from the child's `/proc/<pid>/status` VmHWM.

## Speed on 20,000 files

| Case | btree | GNU tree | Ratio |
|---|---|---|---|
| default | 22.1 ms (21.2-23.1) | 101.2 ms (98.1-105.8) | 4.6x faster |
| `-a` | 22.8 ms (20.8-23.7) | 102.6 ms (100.3-105.5) | 4.5x faster |
| `-s` | 60.1 ms (59.0-64.6) | 107.4 ms (104.6-177.9) | 1.8x faster |
| `-h` | 60.6 ms (59.4-63.4) | 104.8 ms (102.4-107.4) | 1.7x faster |
| `-L 1` | 22.1 ms (21.7-24.6) | 101.3 ms (99.6-102.7) | 4.6x faster |
| `-d` | 9.9 ms (9.6-10.8) | 41.5 ms (39.9-44.5) | 4.2x faster |

## Peak memory

| Tool | Peak RSS on the same tree |
|---|---|
| btree | 9.9 MiB |
| GNU tree | 8.5 MiB |

## Correctness

19 flag combinations produce byte-identical output to GNU tree after
normalizing its non-breaking-space padding, including `-a`, `-L`, `-d`, `-P`,
`-I`, `-r`, `--dirsfirst`, `-F`, `-p`, `-Q`, `-s`, `-h`, `--si`, `-i`,
`--charset ascii`, `--prune`, `--filelimit` and `-f`. `-t` is excluded because
the ordering difference is documented in the README.

Deep recursion was tested at 500, 1,000 and 1,500 nested directories. Both
tools completed every depth.

## Limits

On a 5,000-file tree, GNU tree took a median 71.1 ms under `C.UTF-8` and
42.0 ms under `C`, so part of the gap is its locale-aware collation. The rest is
not attributed. No profiler (`strace`, `perf`) is installed on this machine, so
the remaining limiter is inferred rather than measured, likely per-line output
and allocation.
