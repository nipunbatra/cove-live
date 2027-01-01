"""X11, fresh Xvfb instance with Openbox. Pass the listlab binary path.
Pass filenames as arguments, excluding their generation from launch timing.
"""
import os, statistics, subprocess as sp, sys, tempfile, time
from pathlib import Path
from Xlib import X, display

def x(*args):
    return sp.check_output(['xdotool',*args],text=True).strip()

def footprint(pid):
    return int(next(l for l in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines()
                    if l.startswith('Pss:')).split()[1])/1024

def measure(title,command,env,box):
    start=time.monotonic()
    child=sp.Popen(command,env=env)
    try:
        while time.monotonic()-start<12:
            try:
                key=x('search','--onlyvisible','--name',f'^{title}$')
                if key: break
            except sp.CalledProcessError: pass
            time.sleep(.008)
        else: raise RuntimeError(title+' failed to map')
        mapped=round((time.monotonic()-start)*1000,1)
        x('windowactivate','--sync',key,'sleep','1')
        w=d.create_resource_object('window',int(key))
        def image(): return w.get_image(*box,X.ZPixmap,0xffffffff).data
        def step(direction):
            before=image()
            start=time.monotonic()
            if direction in ('4','5'):
                x('mousedown',direction,'mouseup',direction)
            else:
                x('key','--delay','0',direction)
            while image()==before:
                if time.monotonic()-start>2: raise RuntimeError((title,direction,'No change in list'))
                time.sleep(.004)
            elapsed=1000*(time.monotonic()-start)
            time.sleep(.18)
            return elapsed
        step('Down')
        samples=[step(key) for _ in range(10) for key in ('Down','Up')]
        x('mousemove','--window',key,'370','300','sleep','.6')
        wheel=[step(button) for _ in range(10) for button in ('5','4')]
        pids={child.pid,int(x('getwindowpid',key))}
        print(title,'map ms',mapped,'PSS MiB',round(sum(map(footprint,pids)),1),
              'n',len(samples),'median ms',round(statistics.median(samples),1),
              'range',round(min(samples),1),round(max(samples),1),
              'wheel median ms',round(statistics.median(wheel),1),
              'wheel range',round(min(wheel),1),round(max(wheel),1),flush=True)
        x('key','alt+F4')
        child.wait(timeout=4)
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=3)

d=display.Display()
with tempfile.TemporaryDirectory() as root:
    env=dict(os.environ,HOME=root,XDG_RUNTIME_DIR=root,LD_LIBRARY_PATH="/opt/cove/native")
    proj=Path(root)/'Projects'
    proj.mkdir()
    for n in range(3000): (proj/f'record-{n:04}.txt').touch()
    measure('Cove Files',['cove-files'],env,(205,140,185,154))
    measure('Kula List',[sys.argv[1],*sorted(p.name for p in proj.iterdir())],env,(3,61,190,163))
