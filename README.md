# btree

[![BloodPkg](https://bloodpkg.org/badge/ishaan-jindal/btree.svg)](https://bloodpkg.org/pkg/ishaan-jindal/btree/)

[![CI](https://github.com/ishaan-jindal/btree/actions/workflows/ci.yml/badge.svg)](https://github.com/ishaan-jindal/btree/actions/workflows/ci.yml)
[![AUR](https://img.shields.io/aur/version/btree.svg)](https://aur.archlinux.org/packages/btree)

btree is a rewrite of GNU `tree(1)` in pure Blood. It prints a directory tree,
uses only the standard library, and calls no foreign code.

## Status

Early software on top of Blood 0.0.25, which is a pre-alpha release. Expect
both the language and this tool to change.

## Install

On Arch Linux, install the AUR package:

```sh
yay -S btree
```

Elsewhere, build it from source:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood build btree.main -o btree
```

## Usage

```sh
btree [options] [directory ...]
```

Run it with no directory to list the current one.

| Flag | Meaning |
|---|---|
| `-a`, `--all` | show hidden files |
| `-d`, `--dirs-only` | list directories only |
| `-L`, `--level N` | descend only N levels |
| `-f`, `--full-path` | print the full path prefix for each entry |
| `-i`, `--no-indent` | do not print indentation lines |
| `-C`, `--color` | force colorized output |
| `-n`, `--no-color` | turn colorized output off |
| `-s`, `--size` | print the size of each entry |
| `-h`, `--human` | print sizes in human readable form; this is not `--help` |
| `--si` | print sizes in SI units (k, M, G) instead of binary units |
| `-r`, `--reverse` | sort in reverse order |
| `--dirsfirst` | list directories before files |
| `-p`, `--permissions` | print the file type and permission bits |
| `-F`, `--classify` | append a type indicator (`/`, `@`, `*`, `|`, `=`) |
| `-l`, `--follow-links` | follow symlinks to directories |
| `-x`, `--one-file-system` | stay on the root's filesystem |
| `-t`, `--sort-time` | sort by modification time, oldest first |
| `-c`, `--sort-ctime` | sort by status-change time, oldest first |
| `-Q`, `--quote` | quote names and symlink targets |
| `-P`, `--pattern GLOB` | list only files matching GLOB |
| `-I`, `--ignore GLOB` | do not list entries matching GLOB |
| `--filelimit N` | do not descend into directories with more than N entries |
| `--prune` | remove empty directories from the output |
| `--noreport` | do not print the file and directory count at the end |
| `--charset X` | draw with `utf8` or `ascii` |
| `--help` | print help and exit |
| `--version` | print the version and exit |
| `--` | treat every later argument as a path |

Short flags do not combine. Use `-a -s`, not `-as`.

## Examples

```sh
btree
btree -a -L 2 src
btree -d --prune
btree -s -h --charset ascii
btree -P '*.blood' -I target
```

## Source layout

| File | Role |
|---|---|
| `src/types.blood` | `Options`, `Stats` and the small enums shared by every module |
| `src/cli.blood` | argv parsing, help and version |
| `src/tree.blood` | directory walk and tree rendering |
| `src/format.blood` | pure helpers: connectors, colors, sizes, permissions, summary, glob matching |
| `src/main.blood` | wiring, color policy and exit status |
| `src/*_tests.blood` | unit tests for the sibling module, run by `blood test` |

## Testing

```sh
blood check
blood test
```

Module tests live in sibling `*_tests.blood` files and run under `blood test`.
`tests/parity.sh` builds the binary, generates a fixture tree, and diffs btree
against GNU `tree` when tree is installed. `tests/stress.py` adds a flag matrix,
timing, peak memory and deep-recursion probes. `tests/test_render_benchmarks.py`
covers the benchmark renderer. The results are in
[BENCHMARKS.md](BENCHMARKS.md). Release tags benchmark the release build on CI
and add results to BENCHMARKS.md, with raw records under `benchmarks/`.

## How btree differs from tree(1)

- Entries sort byte-wise (C collation), so output is deterministic across locales.
- Indentation uses ordinary spaces where `tree` pads with non-breaking spaces.
- A file argument is listed as a file. `tree` 2.3.2 reports `[error opening dir]`.
- A symlink root is shown as a link, not followed.
- `-d` lists real directories only. `tree` also lists symlinks to directories.
- `--prune` removes empty directories only. `tree` also hides some symlinks.
- A symlink counts as a file. `tree` counts a symlink to a directory as a directory.
- Time sorting compares nanosecond timestamps and breaks ties by name. `tree` compares whole seconds and keeps its directory order.
- `-s` sizes are not column-aligned.

## License

MIT. See [LICENSE](LICENSE).
