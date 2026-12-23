#!/usr/bin/env bash
# Compare btree's structure with GNU tree on a generated fixture.
set -euo pipefail
cd "$(dirname "$0")/.."

export PATH="$HOME/.blood/bin:$PATH"
blood build btree.main -o btree >/dev/null

if ! command -v tree >/dev/null 2>&1; then
    echo "skip: GNU tree is not installed"
    exit 0
fi

fixture=$(mktemp -d)
trap 'rm -rf "$fixture" b.out t.out' EXIT
mkdir -p "$fixture/a/b" "$fixture/empty"
printf 'c\n' > "$fixture/a/b/c.txt"
printf 'd\n' > "$fixture/a/d.blood"
printf 'hidden\n' > "$fixture/a/.hidden"
printf 'e\n' > "$fixture/e.txt"
printf '#!/bin/sh\n' > "$fixture/exec.sh"
chmod +x "$fixture/exec.sh"

# tree pads UTF-8 indentation with non-breaking spaces.
norm() { sed 's/\xc2\xa0/ /g'; }

fail=0
compare() {
    local name=$1
    shift
    ./btree "$@" "$fixture" | norm > b.out
    LC_ALL=C.UTF-8 tree "$@" "$fixture" | norm > t.out
    if diff -u t.out b.out; then
        echo "ok   $name"
    else
        echo "FAIL $name"
        fail=1
    fi
}

compare default
compare all -a
compare level -L 2
compare pattern -P '*.txt'
compare ignore -I a
compare ascii --charset ascii
compare no-indent -i
compare full-path -f
compare dirs -d
compare prune --prune
# Not compared: file roots (tree 2.3.2 reports an error for them) and symlink
# counting (`tree` counts a symlink to a directory as a directory). See README.md.

exit $fail
