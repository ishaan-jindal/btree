# Benchmarks

Measured on 2026-12-23 on Arch Linux, 8-core x86-64, with the fixtures on
tmpfs. The machine was also running the agent session, so absolute times move
between runs. The medians and ranges below come from one interleaved run.

## Method

`tests/stress.py` generates a 20,000-file directory and a mixed tree, then runs
btree and GNU tree 2.3.2 alternately, 9 runs per side, with output to
`/dev/null` under `LC_ALL=C.UTF-8`. Times are medians with the observed range.
Peak RSS is sampled from the child's `/proc/<pid>/status` VmHWM.

## Speed on 20,000 files

| Case | btree | GNU tree | Ratio |
|---|---:|---:|---:|
| default | 20.7 ms (18.0 to 24.1) | 107.0 ms (102.2 to 108.4) | 5.2x faster |
| `-a` | 19.6 ms (18.9 to 20.6) | 103.6 ms (101.2 to 111.9) | 5.3x faster |
| `-s` | 35.0 ms (34.0 to 38.2) | 107.3 ms (103.1 to 111.6) | 3.1x faster |
| `-h` | 36.0 ms (35.1 to 42.8) | 109.0 ms (107.7 to 122.1) | 3.0x faster |
| `-p` | 41.5 ms (39.3 to 41.9) | 110.1 ms (106.1 to 115.3) | 2.7x faster |
| `-F` | 32.1 ms (30.3 to 36.4) | 102.7 ms (95.8 to 108.9) | 3.2x faster |
| `-Q` | 22.7 ms (21.7 to 23.2) | 99.4 ms (95.2 to 100.4) | 4.4x faster |
| `-L 1` | 19.0 ms (18.2 to 20.0) | 98.0 ms (94.9 to 100.0) | 5.2x faster |
| `-d` | 10.3 ms (9.9 to 10.8) | 42.8 ms (41.4 to 45.4) | 4.2x faster |

## Peak memory

| Tool | Peak RSS on the 20,000-file tree |
|---|---:|
| btree | 7.9 MiB |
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
42.0 ms under `C`, so part of the gap is its locale-aware collation.

The remaining btree cost is close to the platform floor. Process startup is
about 1 ms, and reading the 20,000 directory entries alone is about 7.5 ms.
Metadata flags need one lookup per entry. The `-s`, `-h`, `-p` and `-F` rows now
do those lookups in parallel, which is why they are much closer to the default
row than before. The default row is limited by directory reading, sorting and
line construction.

A 100x improvement is not reachable. 100x from the current default would be
0.2 ms, below startup and more than 30x below the directory-read floor.

No profiler (`strace`, `perf`) is installed on this machine, so syscall counts
are inferred from the code path and the flag matrix rather than counted.

## Release benchmarks

The Benchmark workflow runs `tests/stress.py` on the release build for each `v*`
tag on GitHub Actions `ubuntu-latest`, with nine interleaved runs per side. It
commits the raw results to `benchmarks/<tag>.json`, and
`tests/render_benchmarks.py` regenerates the section below from those files.

Shared-runner absolute times depend on the CPU assigned to the job, so compare
the speedup and both sides within one release, and treat small changes across
releases as noise.

<!-- release-benchmarks:start -->
_No release benchmarks recorded yet._
<!-- release-benchmarks:end -->
