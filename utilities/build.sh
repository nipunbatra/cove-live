#!/bin/sh
set -eu
cd "$(dirname "$0")"
compiler=${BLOOD:-blood}
export BLOOD_CALLS=off BLOOD_TOOLCHAIN_AUTO=0
"$compiler" check
"$compiler" test --engine native
"$compiler" lint
"$compiler" build coveutils --release --target wasm32-unknown-unknown --emit cdylib -o ../guest/coveutils.wasm
