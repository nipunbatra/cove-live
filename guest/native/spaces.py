"""Openbox workspace adapter. Snapshots live only for the lifetime of this overview."""
from dataclasses import dataclass
import subprocess
from Xlib import X, display, error
from PIL import Image
from services import Service
from session import row

@dataclass(frozen=True)
class Client:
    xid:int
    desk:int
    name:str
    title:str
    pid:int

EXCLUDE={'Cove-bar','Cove-menu','Cove-dock','Cove-controls','Cove-toast','Cove-widget','Cove-overview'}
def property_list(obj,name):
    data=obj.get_full_property(obj.display.get_atom(name),X.AnyPropertyType)
    return list(data.value) if data is not None else []

def number(obj,name,default=0):
    return (property_list(obj,name) or [default])[0]

def current(root):
    return number(root,'_NET_CURRENT_DESKTOP')

def client(w):
    name=(w.get_wm_class() or ('',''))[-1]
    desk=number(w,'_NET_WM_DESKTOP',0xffffffff)
    if not name or name in EXCLUDE or desk>=4: return
    raw=w.get_full_property(w.display.get_atom('_NET_WM_NAME'),X.AnyPropertyType)
    title=bytes(raw.value).decode('utf8','replace') if raw is not None else w.get_wm_name()
    return Client(w.id,desk,name,(title or name)[:100],number(w,'_NET_WM_PID'))

def capture(win):
    if win.get_attributes().map_state!=X.IsViewable: return
    g=win.get_geometry()
    if g.depth not in (24,32) or not 0<g.width*g.height<=6000000: return
    data=win.get_image(0,0,g.width,g.height,X.ZPixmap,0xffffffff)
    if data is None: return
    img=Image.frombytes('RGB',(g.width,g.height),data.data,'raw','BGRX')
    img.thumbnail((448,252),Image.Resampling.BILINEAR)
    output=Image.new('RGBA',(448,252),(0,0,0,0))
    output.paste(img,((448-img.width)//2,(252-img.height)//2))
    return output.tobytes()

def transfer(client,desk):
    if not 0<=desk<4: raise ValueError('Invalid desktop')
    execute('-ir',hex(client.xid),'-t',str(desk))

def execute(*args):
    subprocess.run(['wmctrl',*args],timeout=2,check=True)

class Spaces(Service):
    def __init__(self):
        self.display=display.Display()
        self.root=self.display.screen().root
        self.clients={}
        self.previews={}
        self.icons={}
        screen=self.root.get_geometry()
        super().__init__(18,'Workspace Overview',min(1100,screen.width-60),min(676,screen.height-170))
        self.here=current(self.root)
        self.page=self.here+1
        self.status='Drag a window to a desk, or select it and choose Move Here. Use arrow keys to browse desks. Return switches.'
        self.active=number(self.root,'_NET_ACTIVE_WINDOW')
        self.focus=0
        from panels import CORE
        composite=bool(self.display.get_selection_owner(self.display.intern_atom('_NET_WM_CM_S0')))
        for xid in reversed(property_list(self.root,'_NET_CLIENT_LIST_STACKING')):
            if len(self.clients)>=32: break
            win=self.display.create_resource_object('window',xid)
            try:
                entry=client(win)
                if not entry: continue
                key=30+len(self.clients)
                self.clients[key]=entry
                if entry.xid==self.active: self.focus=key
                self.icons[key]=CORE.get(entry.name.lower(),('','launcher'))[1]+'.svg'
                if entry.desk==self.here and len(self.previews)<9 and (composite or xid==self.active):
                    data=capture(win)
                    if data: self.previews[key]=data
            except (error.XError,AttributeError,OSError,ValueError): continue
        if 0<self.focus<64:
            self.heading=self.clients[self.focus].title
    def shutdown(self): self.display.close()
    def body(self):
        self.card=row('options4',self.here+1,value=self.focus)
        return [row('client',k,k,c.title,c.name.removeprefix('Cove-').replace('-',' ').title(),
                    c.desk+1,'preview' if k in self.previews else '') for k,c in self.clients.items()]
    def action(self,cmd,num,text):
        try:
            if cmd==141 and 1<=num<=4:
                execute('-s',str(num-1))
            elif cmd in (142,143,144,145,146) and num in self.clients:
                item=self.clients[num]
                win=self.display.create_resource_object('window',item.xid)
                if client(win)!=item:
                    self.status='That window changed. Reopen Overview to refresh.'
                    return
                if cmd==142:
                    execute('-ia',hex(item.xid))
                else:
                    transfer(item,cmd-143)
                    execute('-s',str(cmd-143))
                    execute('-ia',hex(item.xid))
            else: return
            self.closed=True
        except (OSError,error.XError,subprocess.SubprocessError,ValueError):
            self.status='The window manager could not complete this action.'
