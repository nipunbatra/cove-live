#!/bin/sh
# Require Xvfb and xrandr. Simulate unplug without resizing the root framebuffer.
set -eu
if [ "${1:-}" != --test ]; then
    exec xvfb-run -a -s '-screen 0 2560x900x24 -noreset' sh "$0" --test
fi
tmp=$(mktemp -d)
export HOME="$tmp" XDG_RUNTIME_DIR="$tmp" XDG_CONFIG_HOME="$tmp/.config" XDG_CACHE_HOME="$tmp/.cache"
unset WAYLAND_DISPLAY
# Cove draws its own window chrome. Match the live Openbox rule.
cat >"$tmp/rc.xml" <<'XML'
<openbox_config xmlns="http://openbox.org/3.4/rc">
  <theme><keepBorder>no</keepBorder></theme>
  <applications><application class="Cove-files"><decor>no</decor></application></applications>
</openbox_config>
XML
openbox --config-file "$tmp/rc.xml" >"$tmp/log" 2>&1 &
wm=$!
trap 'kill "$wm" 2>/dev/null || :; rm -rf "$tmp"' EXIT
sleep .5
mkdir -p "$HOME/Projects"
touch "$HOME/Projects/Überarbeitete_Projektunterlagen_2027.py" "$HOME/Projects/Échantillons.csv"
cove-files &
app=$!
id=$(timeout 15 xdotool search --onlyvisible --sync --class '^Cove-files$')
xdotool windowactivate --sync "$id" windowsize "$id" 980 584 sleep .6
python3 - "$id" <<'PY'
from Xlib import display
import subprocess as sp,sys,time
sys.path.insert(0,'/opt/cove/native')
import frame
d=display.Display()
root=d.screen().root
win=d.create_resource_object('window',int(sys.argv[1]))
def run(*args): sp.run(args,check=True,stdout=sp.DEVNULL)
def location():
    p=root.translate_coords(win,0,0)
    g=win.get_geometry()
    return p.x,p.y,g.width,g.height
def settle(monitors):
    frame.recover(d,root,2560,900,monitors)
    time.sleep(.17)
    return location()
run('xrandr','--setmonitor','Left','1280/340x900/226+0+0','screen')
for i in range(6):
    run('xrandr','--setmonitor','Right','1280/340x900/226+1280+0','none')
    pair=frame.displays(root)
    assert pair==((0,0,1280,900),(1280,0,1280,900)),pair
    run('xdotool','windowmove',str(win.id),'1520','105')
    time.sleep(.19)
    x,y,w,h=settle(pair)
    assert 1280<=x and x+w<=2560,(x,y,w,h)
    run('xrandr','--delmonitor','Right')
    single=frame.displays(root)
    assert single==pair[:1]
    x,y,w,h=settle(single)
    assert 0<=x and x+w<=1280 and 33<=y and y+h<=810,(x,y,w,h)
print('Six monitor attach and removal cycles passed')
PY
xdotool key alt+F4
wait "$app"
