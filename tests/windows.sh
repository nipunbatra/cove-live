#!/bin/sh
# Run on a fresh test desktop. This only closes windows created by this test.
set -eu
export DISPLAY=${DISPLAY:-:0}
pgrep -x picom >/dev/null
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
mkdir -p "$sandbox/Projects"
echo 'Shortcut proof' >"$sandbox/Projects/example.txt"
for app in files settings software; do
    class="Cove-$app"
    if xdotool search --class "^$class$" >/dev/null 2>&1; then
        echo "Close the existing $app window before running this test."
        exit 1
    fi
    LD_LIBRARY_PATH=/opt/cove/native ldd "/opt/cove/native/cove-$app" > /tmp/cove-linked.txt
    grep -q 'libwgpu_native.so' /tmp/cove-linked.txt
    if grep -Eq 'not found|libgtk-' /tmp/cove-linked.txt; then exit 1; fi
    HOME="$sandbox" "cove-$app" >"/tmp/windows-$app.log" 2>&1 &
    pid=$!
    id=$(timeout 18 xdotool search --sync --onlyvisible --class "^$class$") || {
        tail -c 500 "/tmp/windows-$app.log"
        exit 1
    }
    xdotool windowactivate --sync "$id"
    sleep .5
    xdotool getwindowname "$id" | grep '^Cove '
    if [ "$app" = files ]; then
        # Default window size on the 1440x900 guest. Exercise the real keyboard route.
        xdotool mousemove --window "$id" 302 180 click 1 sleep .25 key ctrl+c
        xdotool sleep .3 mousemove --window "$id" 75 150 click 1 sleep .3 key ctrl+v
        sleep .45
        cmp "$sandbox/Projects/example.txt" "$sandbox/Downloads/example.txt"
        xdotool key ctrl+n sleep .35
        xdotool type --delay 35 'Cove Demo'
        xdotool key Return sleep .45
        test -d "$sandbox/Downloads/Cove Demo"
        echo 'Keyboard copy, paste and new folder passed.'
    fi
    xdotool key ctrl+f
    xdotool type --delay 50 'files'
    sleep .65
    xdotool key Escape
    sleep .35
    xdotool key ctrl+alt+Up
    sleep .45
    xprop -id "$id" _NET_WM_STATE | grep -q MAXIMIZED_VERT
    xdotool key ctrl+alt+Up
    sleep .45
    if xprop -id "$id" _NET_WM_STATE | grep -q MAXIMIZED_VERT; then exit 1; fi
    xdotool key ctrl+w
    timeout 10 tail --pid="$pid" -f /dev/null
    wait "$pid"
    echo "$class opened, zoomed, restored and closed"
done
