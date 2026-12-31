#!/bin/sh
# WebP derivatives of the original VM captures for the hosted gallery.
set -eu
cd "$(dirname "$0")/../docs/images"
mkdir -p gallery
for file in *.png; do
    key=${file%.png}
    cwebp -quiet -sharp_yuv -q 90 "$file" -o "gallery/$key.webp"
    cwebp -quiet -resize 240 150 -q 76 "$file" -o "gallery/$key-thumb.webp"
done
