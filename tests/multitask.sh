#!/bin/sh
# Real Blood windows. Separate sessions and config for every scale.
set -eu
if [ "${1:-}" != --test ]; then
    for size in 1024x768 1280x800 1440x900; do
        echo "Testing $size"
        for n in 0 1 2; do
            xvfb-run -a -s "-screen 0 ${size}x24" sh "$0" --test "$n"
        done
    done
    exit
fi
tmp=$(mktemp -d)
trap 'kill "$wm" 2>/dev/null || :; rm -rf "$tmp"' EXIT
export HOME="$tmp" XDG_RUNTIME_DIR="$tmp" XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache"
unset WAYLAND_DISPLAY
mkdir -p "$HOME/Projects" "$HOME/Downloads" "$HOME/.config/cove"
printf '{"51":%s}\n' "$2" >"$HOME/.config/cove/settings.json"
printf 'First' >"$HOME/Projects/First.txt"
printf 'Second' >"$HOME/Projects/Second.txt"
openbox >"$tmp/log" 2>&1 &
wm=$!
sleep .5
key(){ xdotool key --clearmodifiers "$1" sleep .36; }
ids(){ xdotool search --onlyvisible --class "^Cove-$1$"; }
focus(){ xdotool windowactivate --sync "$1" sleep .47; }
cove-files &
a=$!
first=$(timeout 12 xdotool search --onlyvisible --sync --class '^Cove-files$')
focus "$first"
key Down
key shift+Down
key ctrl+c
key ctrl+shift+n
sleep 1
second=$(ids files|grep -vx "$first")
focus "$second"
key ctrl+l
xdotool type --delay 23 "$HOME/Downloads"
key Return
key ctrl+v
for file in First.txt Second.txt; do cmp "$HOME/Projects/$file" "$HOME/Downloads/$file"; done
echo 'Changed' >"$HOME/Downloads/First.txt"
key ctrl+v
grep -qx Changed "$HOME/Downloads/First.txt"
key Escape
key ctrl+w
focus "$first"
key ctrl+w
wait "$a"
cove-settings &
b=$!
focus "$(timeout 12 xdotool search --onlyvisible --sync --class '^Cove-settings$')"
key ctrl+k
xdotool type --delay 33 "dark"
key Return
sleep .35
python3 - "$2" <<'PY'
import json,sys
from pathlib import Path
data=json.loads((Path.home()/'.config/cove/settings.json').read_text())
assert data["30"]==1 and data["51"]==int(sys.argv[1]),data
PY
key ctrl+w
wait "$b"
echo "Scale $((100+10*$2))% · two windows, group paste, no overwrite and Settings command passed."
