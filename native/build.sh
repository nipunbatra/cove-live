#!/bin/sh
set -eu
cd "$(dirname "$0")"
compiler=${BLOOD:-blood}
export BLOOD_CALLS=off BLOOD_TOOLCHAIN_AUTO=0 BLOOD_CPU=generic
"$compiler" check
"$compiler" test --engine native
"$compiler" lint
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
"$compiler" build covekit --release --target aarch64-unknown-linux-gnu --emit staticlib --emit-header covekit.h -o "$tmp/kit.a"
zig cc -target aarch64-linux-gnu.2.36 -shared -Wl,--whole-archive "$tmp/kit.a" -Wl,--no-whole-archive -lm -lpthread -ldl -Wl,-z,defs -s -o ../guest/native/libcovekit.so
