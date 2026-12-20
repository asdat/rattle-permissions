#!/bin/sh
set -eu
cd "$(dirname "$0")"
./compile.sh
"${PYTHON:-python3}" proof/verify.py
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay < tests/team.txt > build/team.out
build/replay < tests/limits.txt > build/limits.out
for name in team limits; do
    diff -u "tests/$name.expected" "build/$name.out"
    echo "$name replay passed"
done
"${PYTHON:-python3}" tests/mutations.py
for invalid in 'grant 1 0 0 10 42 1 1 1000 2' 'grant 2 0 0 10 42 1 1 1000 2' 'grant 2 2 10 10 42 1 1 1000 2'; do
    if printf '%s\n' 'grant 1 0 0 10 42 1 1 1000 2' "$invalid" | build/replay 2>build/invalid.err; then
        echo "accepted invalid graph: $invalid" >&2
        exit 1
    fi
    grep -Eq 'zero or reused grant ID|invalid parent or second root' build/invalid.err
done
echo "Invalid graph checks passed"
