"""Restart panels independently. Leave application windows alone on theme changes."""
import time,subprocess,os,sys
from pathlib import Path
from PIL import Image
from core import HERE,CONFIG,read_settings

def wallpaper(choice):
    if choice in (3,4):
        from artwork import PB
        dest=CONFIG/'wallpaper.png'
        PB.new_from_file(str(HERE/'assets'/('estuary.svg' if choice==4 else 'horizon.svg'))).savev(str(dest),'png',['compression'],['1'])
    else:
        img=Image.open(HERE/'wallpapers'/('valley.webp','pacific.webp','summit.webp')[choice])
        dest=CONFIG/'wallpaper.jpg'
        img.convert('RGB').save(dest,quality=95)
    subprocess.run(['xwallpaper','--zoom',str(dest)],check=False)

def supervise():
    CONFIG.mkdir(mode=0o700,parents=True,exist_ok=True)
    from Xlib import display
    from frame import recover
    connection=display.Display()
    root=connection.screen().root
    previous_size=None
    procs={}
    previous=None
    while True:
        geometry=root.get_geometry()
        size=(geometry.width,geometry.height)
        if previous_size and previous_size!=size: recover(connection,root,*size)
        previous_size=size
        prefs=read_settings()
        pins=CONFIG/'dock.json'
        state=(prefs,pins.stat().st_mtime_ns if pins.exists() else 0,time.strftime("%Y%m%d"))
        if previous!=state:
            if not previous or previous[0][32]!=prefs[32]: wallpaper(prefs[32])
            if previous:
                # Only restart panels whose geometry or contents changed.
                for name,keys in [('dock',(30,33,34,35,53)),('widget',(30,36,37))]:
                    changed=any(previous[0][key]!=prefs[key] for key in keys)
                    if name=='dock': changed |= state[1:]!=previous[1:]
                    if name in procs and changed: procs.pop(name).terminate()
            previous=state
        for name in ('alerts','bar','dock','widget'):
            if name=='widget' and not (prefs[36] or prefs[37]): continue
            if name not in procs or procs[name].poll() is not None:
                command=[sys.executable,'-B',str(HERE/'alerts.py')] if name=='alerts' else ['cove-'+name]
                procs[name]=subprocess.Popen(command)
        time.sleep(.65)
if __name__=='__main__': supervise()
