# Changelog

All notable changes to btree are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.2] - 2026-12-23

### Changed

- Parallelized per-entry metadata lookups for `-s`, `-h`, `-p`, `-F` and
  color. The 20,000-file `-s` median fell from 62.0 ms to 35.0 ms.
- Reduced walk allocations by preallocating entry vectors, reusing branch
  prefixes, skipping unused path joins, and removing redundant string copies.
- Added a fast path for `-Q` quoting when a name needs no escaping.
- Refreshed `BENCHMARKS.md` with the new measurements.
- `--version` now reports the package version.

## [0.1.1] - 2026-12-23

### Added

- `-r`/`--reverse`, `--dirsfirst`, `-F`/`--classify`, `-p`/`--permissions`,
  `--si`, `-l`/`--follow-links`, `-x`/`--one-file-system`, `-t`/`--sort-time`,
  `-c`/`--sort-ctime` and `-Q`/`--quote`.
- AUR package `btree` and install instructions in the README.
- Release workflow that builds tagged versions, publishes GitHub release
  assets, and updates the AUR package.
- Stress harness in `tests/stress.py` with a 19-case flag matrix against GNU
  tree, wall-time benchmarks, peak memory sampling and deep recursion probes.
- `BENCHMARKS.md` with the measured results.

### Changed

- Time sorting is oldest first, matching `tree(1)`.

### Fixed

- `-h` now implies `-s`, and the root line shows its size.
- The summary counts the root directory, as `tree(1)` does.
- Size precision and the separator after the size tag match `tree(1)`.

## [0.1.0] - 2026-12-23

### Added

- Initial release. A pure-Blood `tree(1)` clone with no FFI and no
  dependencies outside `std`.
- Tree rendering with UTF-8 or ASCII connectors, hidden entries, depth limits,
  patterns, ignore globs, pruning, file limits, full paths and a summary.
- Color output, symlink targets, and `-h`, `-s`, `-d`, `-i`, `-C`, `-n`,
  `--charset`, `--noreport`, `--help` and `--version`.
