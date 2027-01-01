#!/bin/sh
# Run on a disposable English 1440x900 desktop at standard scale.
set -eu
export DISPLAY=${DISPLAY:-:0} XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
box=$(mktemp -d)
trap 'rm -rf "$box"' EXIT
mkdir -p "$box/Projects"
start() {
    cls="^Cove-$1$"
    if xdotool search --class "$cls" >/dev/null; then exit 1; fi
    HOME="$box" "cove-$1" >"$box/log" 2>&1 &
    pid=$!
    id=$(timeout 12 xdotool search --sync --onlyvisible --class "$cls")
    xdotool windowactivate --sync "$id" sleep .75
    xprop -id "$id" _NET_FRAME_EXTENTS | grep -E '= (0, 0, 0, 0|1, 1, 1, 1)$'
}
finish() {
    xdotool key alt+F4
    timeout 10 tail --pid="$pid" -f /dev/null
    wait "$pid"
}
start editor
xdotool type --delay 40 'print(19)'
xdotool key ctrl+l sleep .3 key ctrl+a sleep .21 type --delay 35 'demo.py'
xdotool key ctrl+s sleep .54
printf 'print(19)' | cmp - "$box/Projects/demo.py"
finish
start files
xdotool key ctrl+f sleep .28 type --delay 29 'ext:'
xdotool sleep .54 key F1 sleep .42 key Escape sleep .46 type --delay 35 'py'
xdotool sleep .56 key ctrl+shift+s sleep .49
grep -q 'ext:py' "$box/.config/cove/searches.json"
finish
start calendar
xdotool key ctrl+Down sleep .38 key ctrl+n sleep .3 type --delay 38 '10:30 Workshop'
xdotool key Return sleep .48
python3 - "$box/.config/cove/calendar.db" <<'CHECK'
import datetime,sqlite3,sys
date = datetime.date.today()+datetime.timedelta(days=1)
with sqlite3.connect(sys.argv[1]) as db:
    assert db.execute('SELECT day,title FROM event').fetchall()==[(int(date.strftime('%Y%m%d')), '10:30 Workshop')]
CHECK
finish
start monitor
xdotool mousemove --window "$id" 298 38 sleep .23 click --repeat 2 --delay 145 1 sleep .6
xprop -id "$id" _NET_WM_STATE | grep MAXIMIZED_VERT
xdotool key ctrl+f sleep .3 type --delay 33 'python'
finish
start launcher
xdotool type --delay 45 'text:print'
xdotool sleep .9 key F7 sleep .18
pgrep -x espeak-ng
finish
echo 'App frames, filename and search focus, date navigation, event creation, zoom and speech passed.'
