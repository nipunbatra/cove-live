"""Sample X11 client pixels in an idle 1440x900 Cove VM at standard scale."""
import os, subprocess as sp, tempfile, time
from pathlib import Path
from Xlib import X, display

os.environ.setdefault('XAUTHORITY',str(Path.home()/'.Xauthority'))
d=display.Display()
now=time.monotonic

def until(check,start):
    while now()-start < 10:
        if check(): return round((now()-start)*1000,1)
        time.sleep(.008)
    raise TimeoutError('Expected pixels did not appear')

def pixels(x,y,w,h):
    data=win.get_image(x,y,w,h,X.ZPixmap,0xffffffff).data
    return zip(data[2::4],data[1::4],data[::4])

def painted():
    # Require green and red window controls in the top left.
    p=list(pixels(0,0,102,100))
    return any(r>220 and g<135 and b<130 for r,g,b in p) and any(g>145 and r<105 and b<130 for r,g,b in p)

def found():
    # Blue source file art in the selected match inspector.
    return sum(b>170 and b-r>80 for r,g,b in pixels(593,240,118,101))>45

def x(*args):
    return sp.check_output(['xdotool',*args],text=True).strip()

with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
    for i in range(4000):
        n=[0,512,4096,32768,131072][i%5]
        (Path(folder)/f'sample-{i}.py').write_text('x'*n+('solar' if i%200==0 else 'wind'))
    for app in ['files','editor','calendar','launcher']:
        cls=f'^Cove-{app}$'
        if sp.run(['xdotool','search','--class',cls],stdout=sp.DEVNULL).returncode!=1:
            raise RuntimeError('Close '+app)
        start=now()
        child=sp.Popen(['cove-'+app],env=dict(os.environ,HOME=folder))
        win=None
        try:
            key=sp.check_output(['timeout','12','xdotool','search','--onlyvisible','--sync','--class',cls],text=True).strip()
            win=d.create_resource_object('window',int(key))
            print(app,'controls ms',until(painted,start),flush=True)
            x('windowactivate','--sync',key,'sleep','.4')
            if app=='launcher':
                for _ in range(5):
                    x('key','ctrl+a','type','--delay','5','text:solax')
                    time.sleep(.48)
                    assert not found()
                    x('key','shift+Left','sleep','.10')
                    start=now()
                    x('key','r')
                    print('match ms',until(found,start),flush=True)
                    time.sleep(.4)
                    assert found()
        finally:
            if child.poll() is None:
                if win is None: child.terminate()
                else: sp.run(['wmctrl','-ic',hex(win.id)])
                child.wait(timeout=8)
