#!/bin/sh
# A separate X server and HOME keep the test away from live windows and documents.
set -eu
if [ "${1:-}" != --inside-xvfb ]; then
    exec xvfb-run -a -s "-screen 0 1500x960x24" sh "$0" --inside-xvfb
fi
cd "$(dirname "$0")/../guest/native"
tmp=$(mktemp -d)
cleanup() {
    if [ -n "${app:-}" ]; then kill "$app" 2>/dev/null || :; fi
    if [ -n "${wm:-}" ]; then kill "$wm" 2>/dev/null || :; fi
    rm -rf "$tmp"
}
trap cleanup EXIT
unset WAYLAND_DISPLAY
export HOME="$tmp" XDG_RUNTIME_DIR="$tmp" XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache"
openbox >"$tmp/openbox.log" 2>&1 &
wm=$!
base="$HOME/Projects"
mkdir -p "$base"/Archive "$base"/Field "$base"/Graphics "$base"/Reference
for f in 1 2 3 4 5; do echo "Sample $f" >"$base/$f.txt"; done
sleep .4
python3 session.py files &
app=$!
id=$(timeout 15 xdotool search --sync --onlyvisible --name '^Cove Files$' | head -1)
test -n "$id"
xdotool windowactivate --sync "$id" windowsize "$id" 1140 664
sleep .7
at() { xdotool mousemove --window "$id" "$1" "$2"; }
key() { xdotool key --clearmodifiers "$1"; sleep .32; }
# Project has four folders. Select files 1 through 4 in the list.
at 310 283
xdotool click 1
sleep .2
xdotool keydown Shift
at 320 383
xdotool click 1 keyup Shift
sleep .26
# Enter on an unmatched query should do nothing, Escape must keep the group.
key ctrl+shift+c
xdotool type --delay 30 nothing
key Return
key Escape
# Drag to the second folder, confirm only after verifying that no copy has happened.
at 320 283
xdotool mousedown 1
sleep .13
at 329 224
sleep .14
at 327 176
sleep .21
xdotool mouseup 1
sleep .3
test ! -e "$base/Field/1.txt"
key Return
for f in 1 2 3 4; do cmp "$base/$f.txt" "$base/Field/$f.txt"; done
test ! -e "$base/Field/5.txt"
# Picker search gets focus automatically. Return opens a result, then confirms.
at 310 283
xdotool click 1
sleep .2
key ctrl+shift+c
xdotool type --delay 40 Graphics
key Return
test ! -e "$base/Graphics/1.txt"
key Return
cmp "$base/1.txt" "$base/Graphics/1.txt"
test ! -e "$base/Graphics/2.txt"
key ctrl+w
wait "$app"
app=
echo 'Verified range selection, cancel, drag, confirmation and filtered keyboard copy.'
