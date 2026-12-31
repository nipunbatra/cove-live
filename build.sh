#!/bin/bash
# Run on Apple silicon with Docker, the macOS SDK and Command Line Tools.
# No privileged containers, host mounts, or access to host block devices.
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-dist}
if [ -e "$out" ]; then
    echo "Specify a new output directory to keep existing VM images safe." >&2
    exit 1
fi
mkdir -p "$out"
out=$(cd "$out" && pwd)
src=${COVE_ROOT:-source}
test -s "$src/Cove.html"
test -s "$src/mac/Cove.icns"
base=$(cat build/base-image)
containers=()
images=()
cleanup() {
    for id in "${containers[@]:-}"; do
        [ -z "$id" ] || docker rm -f "$id" >/dev/null || true
    done
    for img in "${images[@]:-}"; do
        [ -z "$img" ] || docker image rm "$img" >/dev/null || true
    done
}
trap cleanup EXIT
create() {
    id=$(docker create --platform linux/arm64 "$@")
    containers+=("$id")
}
start() {
    docker start -a "$id"
    test "$(docker wait "$id")" = 0
}
packages() {
    create "$base" sh /tmp/packages.sh
    docker cp build/packages.sh "$id:/tmp/packages.sh"
    docker cp "build/$1-packages" "$id:/tmp/packages"
    start
    if [ "$1" = guest ]; then
        intermediate=$(docker commit "$id")
        create "$intermediate" sh /tmp/packages.sh
        images=("$intermediate" "${images[@]:-}")
        docker cp build/additions "$id:/tmp/packages"
        start
    fi
    image=$(docker commit "$id")
    images=("$image" "${images[@]:-}")
}
builder=${COVE_BUILDER_IMAGE:-}
guest=${COVE_GUEST_IMAGE:-}
if [ -z "$builder" ]; then packages builder; builder=$image; fi
if [ -z "$guest" ]; then packages guest; guest=$image; fi
create --network none "$guest" sh /tmp/configure.sh
docker cp guest "$id:/opt/cove"
docker cp "$src/Cove.html" "$id:/opt/cove/Cove.html"
docker cp build/configure.sh "$id:/tmp/configure.sh"
start
root=$id
create -i --network none "$builder" sh /input/pack.sh
docker cp build "$id:/input"
docker export "$root" | docker start -ai "$id"
test "$(docker wait "$id")" = 0
docker cp "$id:/out/." "$out/"
create --network none "$guest" sh /input/disk.sh
docker cp build "$id:/input"
start
docker cp "$id:/out/CoveData.tar.gz" "$out/"
create --network none "$builder" sh /convert.sh
docker cp build/external-disks.sh "$id:/convert.sh"
docker cp "$out/CoveData.tar.gz" "$id:/seed.tar.gz"
start
for disk in CoveData.qcow2 CoveData.vdi; do docker cp "$id:/tmp/$disk" "$out/"; done
COVE_ROOT="$src" sh mac/build.sh "$out"
(cd "$out" && shasum -a 256 Cove-Live-arm64.iso 'Cove VM.app/Contents/MacOS/CoveVM' CoveData.* packages.tsv > SHA256SUMS)
echo "Built $out"
