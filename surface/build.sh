#!/bin/sh
# Native Debian arm64. See README.md for pinned SDKs and development packages.
set -eu
cd "$(dirname "$0")"
test "$(uname -s)/$(uname -m)" = Linux/aarch64
compiler=${BLOOD:-blood}
export BLOOD_CC=${BLOOD_CC:-clang-19} BLOOD_CALLS=off BLOOD_TOOLCHAIN_AUTO=0 BLOOD_CPU=generic
"$compiler" --version | grep -F 0.0.27
echo '51d8a711c9a687f824712c42a206800b69f14eff8667a88f2f86936cdef0ebd0  ../guest/native/libwgpu_native.so' | sha256sum -c -
if [ "${1:-}" != --offline ]; then "$compiler" pkg fetch --frozen; fi
"$compiler" check --offline
"$compiler" test --engine native --offline
"$compiler" lint
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
"$compiler" build cove.main --offline -o "$dir/cove"
"$compiler" build gallery.main --offline -o "$dir/cove-gallery"
cc -Wall -Werror -O2 access.c -o "$dir/cove-access" $(pkg-config --cflags --libs atk-bridge-2.0 atk)
LD_LIBRARY_PATH=../guest/native ldd "$dir/cove" "$dir/cove-gallery" "$dir/cove-access" > "$dir/deps"
if grep -E 'not found|libgtk-' "$dir/deps"; then exit 1; fi
install -m 0755 "$dir/cove" "$dir/cove-gallery" "$dir/cove-access" ../guest/native/
