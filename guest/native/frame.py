"""Window operations for the Blood toolbar. Limit each request to its own client."""
from Xlib import X, display, error
import subprocess, time

def constrain(x,y,w,h,sw,sh):
    # Keep the controls and grip reachable, even after the guest display shrinks.
    return max(0,min(x,sw-w)),max(33,min(y,sh-90-h))

class Frame:
    def __init__(self,pid):
        self.display=display.Display()
        self.root=self.display.screen().root
        self.pid=pid
        self.last=0
        self.gesture=None
        self.window=None
    def find(self):
        atom=self.display.intern_atom
        clients=self.root.get_full_property(atom('_NET_CLIENT_LIST'),X.AnyPropertyType)
        for xid in clients.value if clients is not None else []:
            obj=self.display.create_resource_object('window',xid)
            try: value=obj.get_full_property(atom('_NET_WM_PID'),X.AnyPropertyType)
            except error.XError: continue
            if value and value.value[0]==self.pid:
                self.window=obj
                return obj
        raise ValueError('Window unavailable')
    def action(self,cmd):
        win=self.window or self.find()
        if cmd==233:
            self.gesture=None
            now=time.monotonic()
            if now-self.last>.45:
                self.last=now
                return
            self.last=0
            cmd=232
        if cmd in (231,232):
            args=['xdotool','windowminimize',str(win.id)] if cmd==231 else [
                'wmctrl','-ir',hex(win.id),'-b','toggle,maximized_vert,maximized_horz']
            subprocess.run(args,check=True,timeout=1)
            return
        if cmd==238:
            self.gesture=None
            return
        ptr=self.root.query_pointer()
        if cmd in (234,237):
            rect=win.get_geometry()
            pos=self.root.translate_coords(win,0,0)
            screen=self.root.get_geometry()
            self.gesture=(cmd,ptr.root_x,ptr.root_y,pos.x,pos.y,rect.width,rect.height,screen.width,screen.height)
        elif cmd in (235,236) and self.gesture:
            mode,x0,y0,x,y,w,h,sw,sh=self.gesture
            dx,dy=ptr.root_x-x0,ptr.root_y-y0
            if dx*dx+dy*dy>=16:
                self.last=0
                if mode==234:
                    left,top=constrain(x+dx,y+dy,w,h,sw,sh)
                    win.configure(x=left,y=top)
                else:
                    win.configure(width=max(280,min(sw-x,w+dx)),height=max(240,min(sh-y-90,h+dy)))
                self.display.flush()
            if cmd==236:
                self.gesture=None
                screens=displays(self.root)
                if len(screens)>1 and mode==234 and dx*dx+dy*dy>=16:
                    x,y,w,h=recovered((left,top,w,h),sw,sh,screens)
                    win.configure(x=x,y=y,width=w,height=h)
                    self.display.flush()

def dispatch(service,cmd):
    try:
        if not hasattr(service,'frame_host'): service.frame_host=Frame(service.pid_ui)
        service.frame_host.action(cmd)
    except (OSError,ValueError,subprocess.SubprocessError,error.XError): pass

def displays(root):
    try:
        monitors=root.xrandr_get_monitors(True).monitors
        return tuple(sorted((m.x,m.y,m.width_in_pixels,m.height_in_pixels)
                            for m in monitors if m.width_in_pixels>0 and m.height_in_pixels>123))
    except (AttributeError,ValueError,error.XError):
        return ()

def recovered(rect,sw,sh,monitors=()):
    x,y,w,h=rect
    # Prefer the display already containing the most of the window. For gaps
    # and unplugged outputs, break ties by distance between the two centres.
    def score(m):
        a,b,u,v=m
        area=max(0,min(a+u,x+w)-max(a,x))*max(0,min(b+v,y+h)-max(b,y))
        return area,-((2*a+u-2*x-w)**2+(2*b+v-2*y-h)**2)
    if monitors:
        a,b,u,v=max(monitors,key=score)
        left,top,width,height=recovered((x-a,y-b,w,h),u,v)
        return left+a,top+b,width,height
    width=min(w,sw)
    height=min(h,max(1,sh-123))
    left,top=constrain(x,y,width,height,sw,sh)
    return left,top,width,height

def recover(connection,root,sw,sh,monitors=()):
    """Fit normal Cove clients back into the work area after a display resize."""
    atom=connection.intern_atom
    clients=root.get_full_property(atom('_NET_CLIENT_LIST'),X.AnyPropertyType)
    for xid in clients.value if clients is not None else []:
        try:
            win=connection.create_resource_object('window',xid)
            cls=(win.get_wm_class() or ('',''))[-1]
            if cls not in {'Cove-files','Cove-software','Cove-settings','Cove-overview','Cove-launcher','Cove-editor','Cove-preview',
                           'Cove-calendar','Cove-calc','Cove-monitor','Cove-terminal','Cove-notifications'}: continue
            state=win.get_full_property(atom('_NET_WM_STATE'),X.AnyPropertyType)
            if state and atom('_NET_WM_STATE_MAXIMIZED_VERT') in state.value: continue
            r=win.get_geometry()
            pos=root.translate_coords(win,0,0)
            before=pos.x,pos.y,r.width,r.height
            x,y,w,h=recovered(before,sw,sh,monitors)
            if before!=(x,y,w,h): win.configure(x=x,y=y,width=w,height=h)
        except error.XError: continue
    connection.flush()
