#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
out=${1:-.}
bundle="$out/Cove VM.app/Contents"
mkdir -p "$bundle/MacOS" "$bundle/Resources"
cp mac/Info.plist "$bundle"
cp "${COVE_ROOT:-source}/mac/Cove.icns" "$bundle/Resources/"
cp "$out/CoveData.tar.gz" "$bundle/Resources/"
xcrun swiftc -O -target arm64-apple-macos14.0 -swift-version 5 mac/main.swift -o "$bundle/MacOS/CoveVM"
codesign --force -s - --entitlements mac/entitlements.plist "$out/Cove VM.app"
codesign --verify --strict --deep "$out/Cove VM.app"
