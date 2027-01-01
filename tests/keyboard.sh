#!/bin/sh
# A fresh guest desktop. Only the disposable home should receive a file change.
set -eu
export DISPLAY=${DISPLAY:-:0}
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
for app in files launcher overview calc; do
    if xdotool search --class "^Cove-$app$" >/dev/null; then exit 1; fi
done
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
export HOME="$dir"
mkdir -p "$dir/Projects/Design"
echo 'summer solar' >"$dir/Projects/Design/notes.txt"
front() {
    win=$(timeout 12 xdotool search --onlyvisible --sync --class "^Cove-$1$")
    xdotool windowactivate --sync "$win" sleep .82
}
xdotool key ctrl+alt+1 sleep .34
cove-launcher >"$dir/launcher.log" 2>&1 &
launcher=$!
front launcher
xdotool type --delay 38 'text:solar'
xdotool sleep .82 key ctrl+Return
front files
files=$win
wait "$launcher"
xdotool key ctrl+n sleep .36 type --delay 37 'From search'
xdotool key Return sleep .56
test -d "$dir/Projects/Design/From search"
cove-calc >"$dir/calc.log" 2>&1 &
calc=$!
front calc
xdotool key F8
front overview
xdotool key Down sleep .34 key ctrl+Return sleep .7
test "$(xdotool getactivewindow)" = "$files"
xdotool key alt+F4 sleep .42
front calc
xdotool key alt+F4
wait "$calc"
echo 'Revealing a search result and activating a second window by keyboard passed.'
