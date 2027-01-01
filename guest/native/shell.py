"""Restart panels independently. Leave application windows alone on theme changes."""
import time,subprocess,os,sys
from pathlib import Path
from PIL import Image,ImageDraw
from core import HERE,CONFIG,read_settings

def wallpaper(choice):
    if choice==3:
        img=Image.new('RGB',(1920,1200),'#fc9559')
        draw=ImageDraw.Draw(img)
        for y,color,amp,phase in ((200,'#ea4b60',140,.7),(500,'#117ace',190,-1.3),(790,'#1d4696',120,.6)):
            from math import sin
            draw.polygon([(x,y+amp*sin(x/460+phase)) for x in range(1921)]+[(1920,1200),(0,1200)],fill=color)
    else:
        img=Image.open(HERE/'wallpapers'/('valley.webp','pacific.webp','summit.webp')[choice])
    dest=CONFIG/'wallpaper.jpg'
    img.convert('RGB').save(dest,quality=95)
    subprocess.run(['xwallpaper','--zoom',str(dest)],check=False)

def supervise():
    CONFIG.mkdir(mode=0o700,parents=True,exist_ok=True)
    procs={}
    previous=None
    while True:
        prefs=read_settings()
        pins=CONFIG/'dock.json'
        state=(prefs,pins.stat().st_mtime_ns if pins.exists() else 0,time.strftime("%Y%m%d"))
        if previous!=state:
            if not previous or previous[0][32]!=prefs[32]: wallpaper(prefs[32])
            if previous:
                for name in ('dock','widget'):
                    if name in procs: procs[name].terminate()
            previous=state
        for name in ('alerts','bar','dock','widget'):
            if name=='widget' and not (prefs[36] or prefs[37]): continue
            if name not in procs or procs[name].poll() is not None:
                command=[sys.executable,'-B',str(HERE/'alerts.py')] if name=='alerts' else ['cove-'+name]
                procs[name]=subprocess.Popen(command)
        time.sleep(.65)
if __name__=='__main__': supervise()
