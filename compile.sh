#!/bin/sh
set -eu
mkdir -p build
sed '/^#\[total\]$/d; /^    ensures .*}$/d' permissions/src/lib.rt > build/permissions.rs
rustc --edition 2024 --crate-type lib -C overflow-checks=yes --emit mir build/permissions.rs -o build/permissions.mir
