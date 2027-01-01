#!/bin/sh
# Run on an isolated X server and session bus. Never replace a user's Orca process.
set -eu
if [ "${1:-}" != --isolated ]; then
    tmp=$(mktemp -d)
    trap 'rm -rf "$tmp"' EXIT
    export HOME="$tmp" XDG_RUNTIME_DIR="$tmp" XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache"
    unset DBUS_SESSION_BUS_ADDRESS AT_SPI_BUS_ADDRESS WAYLAND_DISPLAY
    exec_test=$(realpath "$0")
    xvfb-run -a -s '-screen 0 1440x900x24' dbus-run-session -- sh "$exec_test" --isolated
    exit
fi
mkdir -p "$HOME/.config/cove" "$HOME/Projects"
echo '{"56":1}' >"$HOME/.config/cove/settings.json"
touch "$HOME/Projects/Jasmine.txt" "$HOME/Projects/Lagoon.csv" "$HOME/Projects/Orchid.py"
export NO_AT_BRIDGE=0
# Allow speech-dispatcher to finish utterances on a headless builder.
mkdir -p "$XDG_CONFIG_HOME/speech-dispatcher"
printf '%s\n' 'AudioOutputMethod "alsa"' 'AudioALSADevice "null"' 'AddModule "espeak-ng" "sd_espeak-ng" "espeak-ng.conf"' 'DefaultModule espeak-ng' >"$XDG_CONFIG_HOME/speech-dispatcher/speechd.conf"
openbox >"$HOME/wm" 2>&1 &
wm=$!
orca --debug-file "$HOME/trace" >"$HOME/log" 2>&1 &
reader=$!
trap 'kill "$reader" "$wm" "$app" 2>/dev/null || :; wait "$reader" 2>/dev/null || :' EXIT
sleep 2
cove-files >"$HOME/client" 2>&1 &
app=$!
id=$(timeout 12 xdotool search --onlyvisible --sync --class '^Cove-files$')
xdotool windowactivate --sync "$id" sleep 1.7
python3 - <<'PY'
import subprocess,time,pyatspi as a
def check(*keys):
    if keys:
        subprocess.run(['xdotool',*keys],check=True)
        time.sleep(.96)
    desktop=a.Registry.getDesktop(0)
    window=next(app for app in desktop if app.name=="Cove Files")[0]
    rows=[(x.getRoleName(),x.name,x.getState().contains(a.STATE_FOCUSED),x.getState().contains(a.STATE_SELECTED)) for x in window]
    print([r for r in rows if r[2]], [r[1] for r in rows if r[3]],flush=True)
    return rows
def focus(key,role,label):
    rows=check('key',key) if key else check()
    current=[r for r in rows if r[2]]
    assert len(current)==1 and current[0][0]==role and current[0][1].startswith(label),current
    return rows
focus(None,'heading','Projects')
focus('Down','list item','Jasmine.txt')
rows=focus('shift+Down','list item','Lagoon.csv')
assert len([r for r in rows if r[0]=='list item' and r[3]])==2
focus('ctrl+f','entry','Search in Projects')
sheet=focus('F1','dialog','Files shortcuts')
assert all('Jasmine' not in r[1] for r in sheet)
focus('Escape','entry','Search in Projects')
focus('ctrl+n','entry','New folder')
focus('Escape','entry','Search in Projects')
focus('ctrl+k','list item','Open a file')
focus('Escape','list item','Lagoon.csv')
PY
kill -0 "$reader" || { cat "$HOME/log"; tail -10 "$HOME/trace"; exit 1; }
xdotool key alt+F4
wait "$app"
sleep 2
kill "$reader" || :
sleep .3
if grep -E 'CRITICAL|Traceback' "$HOME/client"; then exit 1; fi
grep 'SPEECH OUTPUT' "$HOME/trace" |cut -c1-104|tail -35
for label in Jasmine.txt Lagoon.csv 'Search in Projects' 'New folder' 'Open a file'; do
    grep 'SPEECH OUTPUT' "$HOME/trace" | grep -Fq "$label"
    grep 'FOCUS MANAGER: Locus of focus' "$HOME/trace" | grep -Fq "$label"
done
echo 'Orca focus verified'
