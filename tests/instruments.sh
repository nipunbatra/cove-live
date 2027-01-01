#!/bin/sh
# Run on an idle desktop. Open only disposable app windows with an isolated home.
set -eu
export DISPLAY=${DISPLAY:-:0}
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
for app in calendar calc monitor; do
    class="^Cove-$app$"
    if xdotool search --class "$class" >/dev/null; then exit 1; fi
    LD_LIBRARY_PATH=/opt/cove/native ldd "/opt/cove/native/cove-$app" >"$sandbox/linked"
    grep -q libwgpu_native "$sandbox/linked"
    if grep -Eq 'not found|libgtk-' "$sandbox/linked";then exit 1;fi
    HOME="$sandbox" "cove-$app" >"$sandbox/$app.log" 2>&1 &
    pid=$!
    win=$(timeout 12 xdotool search --sync --onlyvisible --class "$class")
    xdotool windowactivate --sync "$win" sleep .65
    case "$app" in
      calendar)
        xdotool mousemove --window "$win" 710 126 click 1
        xdotool type --delay 28 '10:30 Design review'
        xdotool key Return sleep .5
        python3 - "$sandbox/.config/cove/calendar.db" <<'CHECK'
import sqlite3,sys
with sqlite3.connect(sys.argv[1]) as db:
    assert db.execute("SELECT title FROM event").fetchall()==[('10:30 Design review',)]
CHECK
        xdotool key ctrl+Right sleep .4 key ctrl+Left ;;
      calc)
        xdotool type --delay 45 '12*5'
        xdotool key Return sleep .45 key ctrl+c
        if command -v xclip >/dev/null; then test "$(xclip -selection clipboard -out)" = 60; fi ;;
      monitor)
        xdotool mousemove --window "$win" 652 37 click 1
        xdotool type --delay 35 'python'
        xdotool sleep 1.3 mousemove --window "$win" 493 36 click 1 ;;
    esac
    xdotool key alt+F4
    timeout 10 tail --pid="$pid" -f /dev/null
    wait "$pid"
    echo "$app passed"
done
