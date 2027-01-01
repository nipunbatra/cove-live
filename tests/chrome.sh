#!/bin/sh
# Use a fresh 1440x900 test desktop, with no other application windows open.
set -eu
export DISPLAY=${DISPLAY:-:0} XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
for app in files overview;do
    if xdotool search --class "^Cove-$app$" >/dev/null;then exit 1;fi
done
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkdir -p "$dir/.config/cove"
echo '{"54":1}' > "$dir/.config/cove/settings.json"
start() {
    HOME="$dir" cove-files >>"$dir/log" 2>&1 &
    pid=$!
    id=$(timeout 15 xdotool search --onlyvisible --sync --class '^Cove-files$')
    xdotool windowactivate --sync "$id" sleep .68
}
end_window() {
    xdotool windowactivate --sync "$id" key alt+F4
    timeout 10 tail --pid="$pid" -f /dev/null
    wait "$pid"
}
zoom() {
    xdotool mousemove --window "$id" 350 29 click --repeat 2 --delay 145 1 sleep .62
}
xdotool key ctrl+alt+1 sleep .35
start
zoom
xprop -id "$id" _NET_WM_STATE | grep MAXIMIZED_VERT
zoom
if xprop -id "$id" _NET_WM_STATE | grep -q MAXIMIZED_VERT; then exit 1; fi
xdotool key ctrl+t sleep .38 key ctrl+l sleep .35
xdotool type --delay 38 '~/Documents'
xdotool key Return sleep .4 key ctrl+1 sleep .44
end_window
grep -q Documents "$dir/.config/cove/tabs.json"
start
xdotool key ctrl+n sleep .4
xdotool type --delay 35 'Restored'
xdotool key Return sleep .5
test -d "$dir/Documents/Restored"
xdotool key F8
timeout 15 xdotool search --onlyvisible --sync --class '^Cove-overview$' >/dev/null
xdotool sleep .96 mousemove 410 370 mousedown 1 sleep .3 mousemove 505 268 sleep .27 mousemove 604 175 sleep .38 mouseup 1 sleep .84
xprop -id "$id" _NET_WM_DESKTOP | grep '= 1$'
xdotool key ctrl+alt+2 sleep .54
end_window
xdotool key ctrl+alt+1 sleep .42
echo 'Double-click zoom, tab restore and workspace drop passed.'
