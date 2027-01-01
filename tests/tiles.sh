#!/bin/sh
# Requires the default 1440x900 guest resolution. Run on a disposable desktop.
set -eu
export DISPLAY=${DISPLAY:-:0} XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
test "$(xdotool getdisplaygeometry)" = "1440 900"
for app in files settings; do
    if xdotool search --class "^Cove-$app$" >/dev/null; then exit 1; fi
done
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkdir -p "$dir/.config/cove"
echo '{"51":2,"52":1}' > "$dir/.config/cove/settings.json"
tile() {
    HOME="$dir" "cove-$1" >"$dir/$1.log" 2>&1 &
    pid=$!
    id=$(timeout 14 xdotool search --onlyvisible --sync --class "^Cove-$1$")
    xdotool windowactivate --sync "$id" sleep .92 key "ctrl+alt+$2" sleep .56
    eval "$(xdotool getwindowgeometry --shell "$id")"
    test "$WIDTH" -ge 705
    test "$WIDTH" -le 720
    test "$Y" -ge 32
    test "$((Y+HEIGHT))" -le 815
}
tile files Left
edge=$((X+WIDTH))
first=$id
left=$pid
tile settings Right
test "$edge" -le "$X"
test "$((X+WIDTH))" -le 1440
xdotool key ctrl+3 sleep .38 key ctrl+w sleep .46 windowactivate --sync "$first" sleep .29 key F1 sleep .46 key Escape sleep .4 key ctrl+w
timeout 10 tail --pid="$pid" --pid="$left" -f /dev/null
wait "$pid"
wait "$left"
echo 'Non-overlapping Files and Settings at 120% passed.'
