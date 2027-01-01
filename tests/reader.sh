#!/bin/sh
# Run in a fresh Cove VM with Files closed and the default reader setting off.
set -eu
export DISPLAY=${DISPLAY:-:0}
export XDG_RUNTIME_DIR=${XDG_RUNTIME_DIR:-/run/user/$(id -u)}
export DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/bus}
! pgrep -x orca >/dev/null || exit 1
! pgrep -x cove-files >/dev/null || exit 1
dir=$(mktemp -d)
cleanup() {
    if [ "${active:-}" ]; then xdotool key ctrl+alt+o; fi
    if [ "${win:-}" ]; then wmctrl -ic "$(printf '0x%x' "$win")" || :; fi
    rm -rf "$dir"
}
trap cleanup EXIT
cove-files --folder "$HOME/Projects" >"$dir/client" 2>&1 &
win=$(timeout 12 xdotool search --onlyvisible --sync --class '^Cove-files$')
xdotool windowactivate --sync "$win" sleep .7
for i in 1 2; do
    xdotool key ctrl+alt+o
    active=1
    sleep 3
    pgrep -x orca
    pgrep -x cove-access
    timeout 5 parec -d "$(pactl get-default-sink).monitor" --raw --format=s16le --channels=1 --rate=22050 >"$dir/audio" &
    p=$!
    sleep .4
    xdotool key Down sleep .8 key ctrl+f sleep .6
    python3 - <<'PY'
import pyatspi as a
app=next(x for x in a.Registry.getDesktop(0) if x.name=='Cove Files')
focus=[x.name for x in app[0] if x.getState().contains(a.STATE_FOCUSED)]
print('Focus',focus)
assert len(focus)==1 and focus[0].startswith('Search in Projects')
PY
    wait "$p" || test $? = 124
    python3 - "$dir/audio" <<'PY'
import array,sys
with open(sys.argv[1],'rb') as f: data=array.array('h',f.read())
print('Guest sink samples',len(data),'peak',max(data,default=0))
assert max(data,default=0)>0
PY
    xdotool key Escape sleep .3 key ctrl+alt+o
    active=''
    # Orca can finish an utterance before exiting. The supervisor reaps
    # terminated children on its next poll. Check both processes, including zombies.
    tries=0
    while pgrep -x 'orca|cove-access' >/dev/null; do
        tries=$((tries+1))
        if [ "$tries" -gt 32 ]; then ps -C orca,cove-access -o pid,ppid,state,comm; exit 1; fi
        sleep .25
    done
    echo "Clean shutdown after $tries polls"
done
echo 'Reader startup, field focus, audio and cleanup passed twice.'
