#!/bin/sh
# On an idle, fresh Cove desktop. All filesystem changes stay in a throwaway home.
set -eu
export DISPLAY=${DISPLAY:-:0} XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
for app in files overview launcher gallery; do
    if xdotool search --class "^Cove-$app$" >/dev/null; then echo "Close $app first"; exit 1; fi
done
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
front() {
    win=$(timeout 15 xdotool search --sync --onlyvisible --class "^Cove-$1$"|head -1)
    test -n "$win"
    xdotool windowactivate --sync "$win" sleep .6
}
new_folder() {
    xdotool key ctrl+n sleep .32
    xdotool type --delay 36 "$1"
    xdotool key Return sleep .5
}
xdotool key ctrl+alt+1 sleep .45
HOME="$dir" cove-files >"$dir/log" 2>&1 &
pid=$!
front files
id=$win
xdotool key ctrl+t sleep .35 key ctrl+l sleep .32
xdotool type --delay 40 '~/Downloads'
xdotool key Return sleep .44
new_folder Sample
test -d "$dir/Downloads/Sample"
xdotool key ctrl+Tab sleep .4
new_folder Project
test -d "$dir/Projects/Project"
xdotool key ctrl+shift+Tab sleep .35 key ctrl+w sleep .4
new_folder Original
test -d "$dir/Projects/Original"
xdotool key ctrl+alt+shift+2 sleep .7
xprop -id "$id" _NET_WM_DESKTOP | grep -q '= 1$'
xdotool key ctrl+alt+2 sleep .65
xdotool search --onlyvisible --class '^Cove-files$' | grep -qx "$id"
xdotool key F8
front overview
xdotool key Escape sleep .55
xdotool windowactivate --sync "$id" key ctrl+w
timeout 10 tail --pid="$pid" -f /dev/null
wait "$pid"
xdotool key ctrl+alt+1 sleep .5 key F9
front launcher
xdotool type --delay 38 'app:gallery'
xdotool key Return
front gallery
xdotool key alt+F4 sleep .45
if xdotool search --class '^Cove-gallery$' >/dev/null;then exit 1;fi
echo 'Tabs, paths, workspace transfer, Overview and gallery search passed.'
