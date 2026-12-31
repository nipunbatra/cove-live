#!/bin/sh
# On an otherwise idle Cove desktop, as the guest account.
set -eu
export DISPLAY=${DISPLAY:-:0}
export XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
mkdir -p "$dir/Projects"
for app in bar dock widget; do
    xdotool search --onlyvisible --class "^Cove-$app$" >/dev/null
done
for app in editor preview launcher notifications terminal; do
    if xdotool search --class "^Cove-$app$" >/dev/null; then
        echo "Close $app before this test.";exit 1
    fi
    LD_LIBRARY_PATH=/opt/cove/native ldd "/opt/cove/native/cove-$app" >"$dir/linked"
    grep -q libwgpu_native "$dir/linked"
    if grep -Eq 'not found|libgtk-' "$dir/linked";then exit 1;fi
    HOME="$dir" "cove-$app" >"$dir/$app.log" 2>&1 &
    pid=$!
    win=$(timeout 15 xdotool search --sync --onlyvisible --class "^Cove-$app$") || {
        cat "$dir/$app.log";exit 1;
    }
    xdotool windowactivate --sync "$win" sleep .6
    case "$app" in
        editor)
            xdotool type --delay 28 'First line'
            xdotool key Return
            xdotool type --delay 28 'Second line'
            xdotool key ctrl+s sleep .45
            printf 'First line\nSecond line' | cmp - "$dir/Projects/Untitled.txt"
            xdotool key ctrl+a
            xdotool type --delay 32 'Recovered on close'
            xdotool key ctrl+w ;;
        preview) xdotool key Right sleep .45 key Left sleep .45 key Escape ;;
        launcher) xdotool type --delay 30 'not-a-real-command';xdotool key Escape ;;
        notifications) xdotool key Escape ;;
        terminal)
            xdotool type --delay 22 'python3 -c "print(6*7)" > result'
            xdotool key Return sleep .7
            grep -qx 42 "$dir/Projects/result"
            xdotool type 'exit'
            xdotool key Return ;;
    esac
    timeout 10 tail --pid="$pid" -f /dev/null
    wait "$pid"
    if [ "$app" = editor ];then grep -q 'Recovered on close' "$dir"/Projects/Recovered-*.txt;fi
    echo "$app passed"
done
xdotool key F9
timeout 12 xdotool search --onlyvisible --sync --class '^Cove-launcher$' >/dev/null
xdotool sleep .5 key Escape
echo 'Session smoke passed'
