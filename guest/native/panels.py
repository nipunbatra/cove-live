"""Linux application discovery, window operations and shell actions."""
import time, json, os, subprocess
from pathlib import Path
from Xlib import display, X, error
from session import spawn,row
from services import Service
from alerts import History
from core import CONFIG,HOME,HERE,fold,atomic
from software import catalog,logo

PINS=CONFIG/'dock.json'
DEFAULT=['firefox-esr','cove-calendar','cove-editor','cove-calc','cove-monitor','cove-preview','cove-terminal','cove-software','cove-settings']
FIXED={'cove-files','cove-launcher','trash'}
CORE={'cove-files':('Files','files'),'cove-launcher':('Applications','launcher'),
      'cove-terminal':('Terminal','terminal'),'cove-settings':('Settings','settings'),
      'cove-software':('Software','store'),'cove-preview':('Preview','preview'),
      'cove-editor':('Text Editor','editor'),'cove-notifications':('Notifications','notes'),
      'cove-gallery':('Cove UI Gallery','gallery'),
      'cove-overview':('Overview','overview'),
      'cove-calendar':('Calendar','calendar'),'cove-monitor':('Activity Monitor','monitor'),
      'cove-calc':('Calculator','calc'),'trash':('Trash','trash')}
def applications():
    apps={name:(title,icon+'.svg',None,'Cove') for name,(title,icon) in CORE.items()}
    for key,entry,file in catalog.entries():
        key=key.removesuffix('.desktop')
        if key in apps or file.stem in apps: continue
        icon={'pcmanfm':'folder.svg','org.xfce.taskmanager':'monitor.svg',
              'org.pulseaudio.pavucontrol':'sound.svg','pavucontrol':'sound.svg'}.get(key) or logo(entry)
        if key=='firefox-esr': icon='/usr/share/icons/hicolor/128x128/apps/firefox-esr.png'
        apps[key]=(catalog.LABELS.get(file.stem,entry.get_display_name()),icon,file,catalog.category(entry))
    return apps

def pins(apps):
    try: saved=json.loads(PINS.read_text())
    except (ValueError,OSError): saved=DEFAULT
    if not isinstance(saved,list): saved=DEFAULT
    return list(dict.fromkeys(k for k in saved if isinstance(k,str) and k in apps and k not in FIXED))[:12]

def toggle(apps,key):
    saved=pins(apps)
    if key in FIXED or key not in apps: return
    if key in saved: saved.remove(key)
    elif len(saved)<12: saved.append(key)
    else: return 'The Dock is full. Remove a favorite first.'
    atomic(PINS,json.dumps(saved))
    return ('Pinned ' if key in saved else 'Unpinned ')+apps[key][0]

def launch(apps,key):
    if key=='trash': spawn('cove-files','7')
    elif key in CORE: spawn(key)
    elif key in apps: spawn('gio','launch',apps[key][2])

def matches(key,wm):
    name=wm.casefold()
    stem=key.rsplit('.',1)[-1].casefold()
    return name in (key.casefold(),stem) or (stem=='firefox-esr' and name.startswith('firefox'))

def dock_slot(index):
    # 24–29 are reserved for wide Settings previews, including index 27.
    return 30+index

class Panel(Service):
    def __init__(self,name,args):
        self.display=display.Display()
        self.root=self.display.screen().root
        self.sw,self.sh=self.screen()
        self.history=History()
        self.icons={}
        self.apps=applications() if name in ('dock','launcher','menu') else {}
        self.pinned=pins(self.apps) if self.apps else []
        self.name=name
        self.started=self.hover=time.monotonic()
        self.right=False
        app,title,w,h={
            'dock':(4,'Cove Dock',740,80),'bar':(5,'Cove Menu Bar',self.sw,33),
            'launcher':(6,'Applications',804,628),'notifications':(7,'Notification Center',490,515),
            'toast':(11,'Cove Banner',390,94),'menu':(12,'Cove Menu',272,140),
            'controls':(17,'Control Center',340,321),'widget':(13,'Cove Today',268,310)
        }[name]
        super().__init__(app,title,min(w,self.sw),min(h,self.sh-140))
        if name=='dock':
            self.keys=['cove-files','cove-launcher',*self.pinned,'trash']
            side=min(self.prefs[33],(self.sw-40)//len(self.keys)-13)
            self.w=(side+13)*len(self.keys)+26
            self.h=side+23
            self.x=(self.sw-self.w)//2
            self.card=row('options4',side,value=int(self.prefs[34] and not self.prefs[53]))
            self.interval=.085 if self.prefs[35] else .42
            self.icons={dock_slot(i):self.apps[k][1] or 'launcher.svg' for i,k in enumerate(self.keys)}
        elif name=='launcher':
            self.keys=sorted((k for k in self.apps if k not in ('trash','cove-launcher')),
                key=lambda k:(k not in CORE,fold(self.apps[k][0])))
            from discovery import Discovery
            self.search=Discovery()
            self.matches=[]
            self.enter=False
            self.interval=.14
            self.problem=''
            slots=[*range(16,24),*range(30,60)]
            self.slots={k:n for k,n in zip(self.keys,slots)}
            self.icons={n:self.apps[k][1] for k,n in self.slots.items()}
            self.icons.update({n:'symbol-'+str(n) for n in range(8,16)})
            self.icons.update({60:'settings.svg',61:'calendar.svg',62:'folder.svg',63:'editor.svg'})
            self.status='Return opens the first result. Right-click an app to change the Dock.'
        elif name=='bar':
            self.icons={16:'cove.svg',1:'system-search',2:'audio-volume-high',3:'preferences-system-notifications',4:'controls.svg',5:'workspaces.svg'}
        elif name=='controls':
            self.x=self.sw-self.w-14
            self.y=43
            self.interval=.24
            self.icons={16:'settings.svg',17:'monitor.svg',18:'calc.svg',19:'calendar.svg'}
        elif name=='widget':
            self.icons={16:'folder.svg',17:'files.svg'}
            self.h=(252 if self.prefs[36] else 31)+(49 if self.prefs[37] else 0)
            self.interval=1
        elif name in ('toast','notifications'):
            self.icons={16:'cove.svg',17:'editor.svg',18:'terminal.svg',19:'files.svg'}
            self.x=self.sw-self.w-15
            self.y=45
        elif name=='menu':
            self.interval=.12
            self.setup_menu(args)
    def shutdown(self):
        if hasattr(self,'search'): self.search.cancel()
        self.display.close()
    def global_open(self,index,reveal):
        from discovery import open_match
        if not 0<=index<len(self.matches): return
        item=self.matches[index]
        try:
            if item.section=='Application':
                if reveal:
                    self.problem=toggle(self.apps,item.target) or 'Files stays in the Dock.'
                    self.pinned=pins(self.apps)
                    self.search.cancel()
                    return
                launch(self.apps,item.target)
            else: open_match(item,reveal)
            self.closed=True
        except (OSError,ValueError):
            self.problem='That item changed or is unavailable. Search again.'
    def prepare_panel(self):
        # A hidden Blood utility window already has an XID. Keep panels out of
        # the WM focus cycle and position them in physical screen coordinates.
        atom=self.display.intern_atom
        for obj in reversed(self.root.query_tree().children):
            try:
                pid=obj.get_full_property(atom('_NET_WM_PID'),X.AnyPropertyType)
                if pid is None or pid.value[0]!=self.pid_ui: continue
                obj.change_attributes(override_redirect=1)
                obj.change_property(atom('_NET_WM_WINDOW_TYPE'),atom('ATOM'),32,
                                    [atom('_NET_WM_WINDOW_TYPE_DOCK')])
                if self.name in ('bar','dock','widget'):
                    alpha=.74 if self.name=='bar' else .88 if self.name=='widget' else .94
                    obj.change_property(atom('_NET_WM_WINDOW_OPACITY'),atom('CARDINAL'),32,[int(alpha*0xffffffff)])
                obj.configure(x=self.x,y=self.y,stack_mode=X.Above)
                self.display.sync()
                return
            except error.XError: continue
    def screen(self):
        g=self.root.get_geometry()
        return g.width,g.height
    def windows(self):
        def prop(name):
            result=self.root.get_full_property(self.display.intern_atom(name),X.AnyPropertyType)
            return list(result.value) if result is not None else []
        self.active=(prop('_NET_ACTIVE_WINDOW') or [0])[0]
        self.open={}
        for win in prop('_NET_CLIENT_LIST_STACKING'):
            try:
                obj=self.display.create_resource_object('window',win)
                app=(obj.get_wm_class() or ('',''))[-1]
                if app and app not in ('Cove-widget','Cove-bar','Cove-menu','Cove-controls','Cove-toast','Cove-dock'):
                    if obj.get_attributes().map_state==X.IsViewable or self.name=='dock':
                        self.open[win]=app
            except error.XError: continue
        if self.name!='dock' and self.active not in self.open and self.open:
            self.active=next(reversed(self.open))
    def setup_menu(self,args):
        self.windows()
        self.mode=args[0] if args else 'system'
        first=lambda v: (v[0],v[1],v[2] if len(v)>2 else '')
        self.key=args[1] if len(args)>1 else ''
        menu={
            'system':[('About Cove Live','about'),('System Settings…','cove-settings','Ctrl Alt S'),
                      ('Software','cove-software'),('Applications','cove-launcher','F9'),
                      ('Hide Today' if self.prefs[36] else 'Show Today','today'),
                      ('Classic Workspace','classic'),('Power Off…','power')],
            'file':[('New Text Document','cove-editor'),('New Terminal','cove-terminal','Ctrl Alt T'),
                    ('New Files Window','cove-files','Ctrl Alt E'),('Preview','cove-preview')],
            'go':[('Home','place5'),('Projects','place1'),('Downloads','place2'),('Mac Folder','place6'),('Trash','place7')],
            'window':[('Tile Left','left'),('Tile Right','right'),('Maximize / Restore','max'),
                      ('Minimize','min'),('Close Window','close','Alt F4')],
            'sound':[('Volume Up','louder'),('Volume Down','quieter'),('Mute / Unmute','mute'),('Sound Settings…','sound')],
            'power':[('Shut Down Now','halt'),('Cancel','cancel')]
        }.get(self.mode,[])
        if self.mode=='window':
            menu.extend((app.removeprefix('Cove-').title(),'focus'+str(win)) for win,app in list(self.open.items())[-8:])
        if self.mode=='app' and self.key in self.apps:
            menu=[('Open '+self.apps[self.key][0],'new')]
            menu.extend(('Show Window '+str(i+1),'focus'+str(win)) for i,(win,app) in enumerate(self.open.items()) if matches(self.key,app))
            if self.key not in FIXED: menu.append(('Remove from Dock','pin'))
        self.choices=list(map(first,menu))
        self.h=12+32*len(menu)
        ptr=self.root.query_pointer()
        self.x=max(5,min(self.sw-self.w-5,ptr.root_x-(134 if self.mode=='app' else 22)))
        self.y=self.sh-self.h-self.prefs[33]-34 if self.mode=='app' else 35

    def body(self):
        if self.name in ('bar','dock','widget') and self.screen()!=(self.sw,self.sh):
            self.closed=True
            return []
        if self.name=='dock':
            self.windows()
            ptr=self.root.query_pointer()
            now=time.monotonic()
            if ptr.root_y>=self.sh-2 or (self.y<self.sh and ptr.root_y>self.y-4 and self.x<=ptr.root_x<=self.x+self.w):
                self.hover=now
            self.y=self.sh-2 if self.prefs[35] and now-self.hover>1.2 else self.sh-self.h-8
            return [row('app',i,dock_slot(i),self.apps[k][0],value=sum(matches(k,app) for app in self.open.values()))
                    for i,k in enumerate(self.keys)]
        if self.name=='bar':
            self.windows()
            active=self.open.get(self.active,'Desktop').removeprefix('Cove-').replace('firefox-esr','Firefox')
            active={'editor':'Text Editor','launcher':'Applications','calc':'Calculator','monitor':'Activity Monitor','overview':'Overview','gallery':'Cove UI Gallery'}.get(active.lower(),active.capitalize())[:24]
            from spaces import current
            desk=current(self.root)+1
            dots=len(self.history.items())
            return [row('button',1,16,hint='Cove'),row('button',2,title=active,value=1),
                    row('button',3,title='File'),row('button',4,title='Go'),row('button',5,title='Window'),row('button',11,5,'Desk '+str(desk),'Workspace overview'),
                    row('space'),row('button',6,1,hint='Search apps and files'),
                    row('button',7,2,hint='Sound'),row('button',8,3,'Quiet' if self.history.quiet() else str(dots or ''),'Notifications'),
                    row('button',10,4,hint='Control Center'),row('button',9,hint='Open Calendar',title=time.strftime('%a %d %b    %H:%M'))]
        if self.name=='controls':
            from core import read_settings
            from preferences import audio
            ptr=self.root.query_pointer()
            if self.x<=ptr.root_x<=self.x+self.w and self.y<=ptr.root_y<=self.y+self.h: self.hover=time.monotonic()
            if time.monotonic()-self.hover>2.1: self.closed=True
            self.prefs=read_settings()
            try: state=audio()
            except (OSError,subprocess.SubprocessError,AttributeError): state={42:0,43:2}
            self.card=row('options4',state[42],state[43],value=int(self.history.quiet()))
            return []
        if self.name=='launcher':
            q=fold(self.query)
            if self.page==1 and q.strip():
                self.search.begin(q,self.apps,self.slots,self.pinned)
                self.matches,pending,limited=self.search.snapshot()
                self.interval=.04 if pending else .14
                if self.enter and (self.matches or not pending):
                    self.enter=False
                    self.global_open(0,False)
                self.status=self.problem or ('Searching Home…' if pending else 'Showing a limited set. Refine your search.' if limited else
                        'Up and Down select   ·   Return opens   ·   Ctrl+Return reveals a file   ·   F7 reads selection')
                self.heading='Search'
                self.card=row('options4',int(pending))
                return [row('result',i+1,m.icon,m.title[:140],m.detail[:120],extra=m.section) for i,m in enumerate(self.matches)]
            self.card=row('options4')
            self.results=[i for i,key in enumerate(self.keys) if (self.page==1 or key in self.pinned or key in FIXED)
                        and q in fold(' '.join((key,self.apps[key][0],self.apps[key][3])))]
            self.results.sort(key=lambda i:not fold(self.apps[self.keys[i]][0]).startswith(q))
            self.heading='Applications' if not q else '1 result' if len(self.results)==1 else f'{len(self.results)} results'
            return [row('app',i+1,self.slots.get(k,0),self.apps[k][0],value=int(k in self.pinned or k in FIXED),
                       tail=self.apps[k][0][:1]) for i in self.results[:250] for k in (self.keys[i],)]
        if self.name=='widget':
            self.heading=time.strftime('%A, %d %b') if self.prefs[36] else ''
            self.card=row('options4',int(time.strftime('%Y%m%d')),title=time.strftime('%H:%M') if self.prefs[36] else '')
            return [row('link',1,16,'Projects'),row('link',2,17,'Downloads')] if self.prefs[37] else []
        if self.name=='menu':
            ptr=self.root.query_pointer()
            if self.x<=ptr.root_x<=self.x+self.w and self.y<=ptr.root_y<=self.y+self.h: self.hover=time.monotonic()
            if time.monotonic()-self.hover>1.25: self.closed=True
            return [row('action',i,title=title,hint=hint) for i,(title,_,hint) in enumerate(self.choices)]
        quiet=self.history.quiet()
        self.card=row('options4',value=int(quiet))
        self.status='Banners paused' if quiet else 'Showing the last 40 notifications on this device'
        items=self.history.items()
        if self.name=='toast':
            items=items[:1]
            if not items or items[0][-1]<time.time() or quiet: self.closed=True
        return [row('alert',n,{'Text Editor':17,'Terminal':18,'Files':19}.get(app,16),title,body,
            extra=app+'   ·   '+time.strftime('%d %b, %H:%M',time.localtime(stamp))) for n,app,title,body,stamp,_ in items]
    def action(self,cmd,num,text):
        if self.name=='dock':
            key=self.keys[num]
            if cmd==101: spawn('cove-menu','app',key); return
            self.windows()
            matches_now=[n for n,wm in self.open.items() if matches(key,wm)]
            if not matches_now: launch(self.apps,key)
            elif self.active in matches_now: spawn('xdotool','windowminimize',str(self.active))
            else: spawn('wmctrl','-ia',hex(matches_now[-1]))
        elif self.name=='controls':
            from preferences import Settings
            if cmd==71: self.history.toggle()
            elif cmd in (30,42,43):
                try: Settings().action(cmd,num)
                except (OSError,subprocess.SubprocessError,ValueError): self.status='Setting unavailable'
            else:
                self.closed=True
                if cmd==100: spawn(('cove-settings','cove-monitor','cove-calc','cove-calendar')[num])
        elif self.name=='launcher':
            if cmd==102: spawn('cove-calc',self.query);self.closed=True
            elif cmd in (91,1,2):
                self.search.cancel()
                self.problem=''
                self.enter=False
                self.status='Return opens the first result. Right-click an app to change the Dock.'
                if cmd==91: self.query=text[:120]
                else: self.page=cmd
            elif cmd in (100,101) and self.query.strip() and self.page==1:
                if not self.matches and self.search.pending and cmd==100: self.enter=True
                else: self.global_open(max(0,num-1),cmd==101)
            elif cmd==3: spawn('cove-software');self.closed=True
            elif cmd in (100,101) and self.results:
                k=self.keys[num-1 if num else self.results[0]]
                if cmd==100: launch(self.apps,k);self.closed=True
                else:
                    self.status=toggle(self.apps,k) or 'Files stays in the Dock.'
                    self.pinned=pins(self.apps)
        elif self.name=='bar':
            if num==6: spawn('cove-launcher')
            elif num==11: spawn('cove-overview')
            elif num==10: spawn('cove-controls')
            elif num==9: spawn('cove-calendar')
            elif num==8: spawn('cove-notifications')
            else: spawn('cove-menu',{1:'system',2:'window',3:'file',4:'go',5:'window',7:'sound'}[num])
        elif self.name=='widget':
            if num>=10000101: spawn('cove-calendar',str(num))
            elif num==3: spawn('cove-calendar')
            else: spawn('cove-files',str(num))
        elif self.name=='menu':
            self.closed=True
            self.select(self.choices[num][1])
        elif cmd==71: self.history.toggle()
        elif cmd==72: self.history.clear()
        elif cmd==73:
            self.history.clear(num)
            self.closed=self.name=='toast'
    def select(self,key):
        if key in CORE: launch(self.apps,key)
        elif key=='today':
            from core import read_settings,save_setting
            save_setting(36,1-read_settings()[36])
        elif key=='new': launch(self.apps,self.key)
        elif key=='pin': toggle(self.apps,self.key)
        elif key.startswith('place'): spawn('cove-files',key[-1])
        elif key.startswith('focus'): spawn('wmctrl','-ia',hex(int(key[5:])))
        elif key=='classic': spawn('cove-workspace')
        elif key=='about': spawn('cove-settings','6')
        elif key=='sound': spawn('pavucontrol')
        elif key=='power': spawn('cove-menu','power')
        elif key=='halt': spawn('sudo','systemctl','poweroff')
        elif key=='mute': spawn('pactl','set-sink-mute','@DEFAULT_SINK@','toggle')
        elif key in ('quieter','louder'): spawn('pactl','set-sink-volume','@DEFAULT_SINK@','+5%' if key=='louder' else '-5%')
        elif self.active in self.open:
            if key=='close': spawn('wmctrl','-ic',hex(self.active))
            elif key in ('max','min','left','right'):
                spawn('xdotool','key','--clearmodifiers','ctrl+alt+'+dict(max='Up',min='Down',left='Left',right='Right')[key])
