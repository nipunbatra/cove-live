"""Guest filesystem operations for Cove Files, running as the desktop user."""
from pathlib import Path
import locations, file_clipboard
import os,ctypes as C,stat,time,shutil,uuid,datetime,json,threading
from core import HOME,PROJECTS,BIN,SHARE,STUDIO,lib,fold,text_call,atomic,read_settings
from session import Session,size,row,spawn,page_rows

KINDS=['file','text','code','data','image','video','audio','document','archive']
BADGES=[8,8,9,10,11,12,13,14,15]
SUPPORTED={'txt','md','log','py','blood','csv','tsv','js','ts','rs','sh','html','css','json','tex','c','cpp','rst'}
HANDLERS={'csv':'libreoffice --calc','tsv':'libreoffice --calc','ods':'libreoffice --calc','xlsx':'libreoffice --calc',
          'doc':'libreoffice --writer','docx':'libreoffice --writer','odt':'libreoffice --writer',
          'pdf':'cove-preview','pptx':'libreoffice --impress','odp':'libreoffice --impress'}
MOVES=C.CDLL(None,use_errno=True).renameat2
MOVES.argtypes=[C.c_int,C.c_char_p,C.c_int,C.c_char_p,C.c_uint]
MOVES.restype=C.c_int
def move_new(src,dst):
    if MOVES(-100,os.fsencode(src),-100,os.fsencode(dst),1)!=0:
        err=C.get_errno()
        raise OSError(err,os.strerror(err),str(dst))
def valid(name):
    if not text_call(lib.ck_name,name): raise ValueError('Enter one valid file name.')
    return name

def read_small(p,limit=512*1024):
    with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError('Choose a regular file.')
        data=f.read(limit+1)
    if len(data)>limit or b'\x00' in data: raise ValueError('Open this file in its own app.')
    return data.decode('utf8')

def allowed(p):
    if p.is_symlink() or not p.is_absolute() or p.resolve()!=p: return False
    if p.is_relative_to(BIN): return False
    return p.is_relative_to(HOME) or p.is_relative_to(SHARE)

def duplicate_name(p):
    stem,suffix=(p.name,'') if p.is_dir() else (p.stem,p.suffix)
    for n in range(1,1000):
        name=stem+(' copy' if n==1 else ' copy '+str(n))+suffix
        if not os.path.lexists(p.with_name(name)): return name
    raise ValueError('No available copy name.')

def copy_regular(src,dst):
    if not allowed(src) or not src.is_file() or not allowed(dst.parent) or not dst.parent.is_relative_to(HOME):
        raise ValueError('Choose a local destination and a regular file.')
    if src.stat().st_size>128*1024*1024: raise ValueError('Use Linux Files for copies over 128 MB.')
    with os.fdopen(os.open(src,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError('Choose a regular file.')
        with dst.open('xb') as out:
            try: shutil.copyfileobj(f,out)
            except OSError:
                dst.unlink(missing_ok=True)
                raise

def trash(src):
    if not allowed(src) or not src.is_relative_to(HOME) or src in (HOME,PROJECTS,BIN.parent,BIN.parent.parent):
        raise ValueError('This folder is reserved.')
    area=BIN/uuid.uuid4().hex
    area.mkdir(parents=True,mode=0o700)
    try:
        atomic(area/'location',str(src))
        move_new(src,area/'item')
    except OSError:
        (area/'location').unlink(missing_ok=True)
        area.rmdir()
        raise
    return area/'item'

def put_back(path):
    if path.parent.parent!=BIN or path.name!='item' or path.resolve()!=path:
        raise ValueError('Invalid Trash entry.')
    dest=Path((path.parent/'location').read_text())
    if not allowed(dest) or not dest.is_relative_to(HOME) or not dest.parent.is_dir():
        raise ValueError('Original folder unavailable.')
    move_new(path,dest)
    (path.parent/'location').unlink()
    path.parent.rmdir()

def rank(query,p,info,kind,terms):
    if not query: return 1
    args=[]
    for x in (query,fold(p.name),fold(str(p.parent)),fold(p.suffix[1:]),kind,''):
        b=x.encode(errors='replace')
        args.extend([b,len(b)])
    score=lib.bf_match(*args,info.st_size,max(0,time.time()-info.st_mtime))
    if not score or not terms: return score
    if kind=='folder' or info.st_size>256*1024: return 0
    try: data=fold(read_small(p,256*1024)).encode()
    except (ValueError,OSError): return 0
    for term in terms:
        neg=term.startswith(b'\xff')
        word=term[1:] if neg else term
        if bool(lib.bf_offset(data,len(data),word,len(word)))==neg: return 0
    return score

def scan(path,query,hidden,stop,progress=None):
    q=fold(query).strip()
    raw=q.encode()
    packed=C.create_string_buffer(len(raw)+1)
    n=lib.bf_body(raw,len(raw),packed,len(packed))
    terms=packed.raw[:n].split(b'\0') if n else []
    stack=[path]
    found=[]
    checked=0
    while stack and checked<12000 and len(found)<3000:
        current=stack.pop()
        try:
            with os.scandir(current) as entries:
                for e in entries:
                    if stop.is_set(): return [],False
                    if checked>=12000 or len(found)>=3000: break
                    if (not hidden and e.name.startswith('.')) or e.is_symlink() or not e.name.isprintable(): continue
                    p=Path(e.path)
                    if p==BIN: continue
                    try: info=e.stat(follow_symlinks=False)
                    except OSError: continue
                    folder=stat.S_ISDIR(info.st_mode)
                    if not folder and not stat.S_ISREG(info.st_mode): continue
                    checked+=1
                    if q and folder and not os.path.ismount(p): stack.append(p)
                    k=text_call(lib.ck_kind,p.suffix[1:].lower())
                    kind='folder' if folder else KINDS[k]
                    weight=rank(q,p,info,kind,terms)
                    if weight:
                        found.append((p,p.name,info,kind,20 if folder else BADGES[k],weight))
                        if terms and progress and len(found)<=40 and not stop.is_set():
                            progress(found[-1])
        except PermissionError:
            if current==path: raise
    return found,checked>=12000 or len(found)>=3000

def open_file(p,kind):
    ext=p.suffix[1:].lower()
    if ext in HANDLERS: spawn(*HANDLERS[ext].split(),p)
    elif kind in ('video','audio'): spawn('mpv','--',p)
    elif kind=='image': spawn('cove-preview',p)
    elif ext in SUPPORTED: spawn('cove-editor' if p.stat().st_size<=60000 else 'mousepad',p)
    else: spawn('pcmanfm','--select',p)

class Files(Session):
    def __init__(self,remember=True):
        self.remember=remember
        prefs=read_settings()
        page=(1,2,5)[prefs[38]]
        super().__init__(1,page)
        self.icons.update({**{n:"symbol-"+str(n) for n in range(30,42)},**{n+14:"symbol-"+str(n) for n in range(30,42)},8:'text-x-generic',9:'text-x-script',10:'x-office-spreadsheet',11:'image-x-generic',
                           12:'video-x-generic',13:'audio-x-generic',14:'x-office-document',15:'package-x-generic'})
        self.places={1:PROJECTS,2:HOME/'Downloads',3:HOME/'Documents',4:HOME/'Pictures',5:HOME,6:SHARE,7:BIN}
        for i,p in self.places.items():
            if i!=6: p.mkdir(parents=True,exist_ok=True)
        self.path=self.places[page]
        self.grid=bool(prefs[39])
        self.hidden=bool(prefs[40])
        self.prev=[]
        self.next=[]
        self.clip=None
        self.chooser=None
        self.notice=""
        self.entries=[]
        self.sort=0
        self.reverse=False
        self.cache=None
        self.limited=False
        self.stop=threading.Event()
        self.pending=None
        self.crumbs=[]
        self.tab=0
        self.tabs=[self.snapshot()]
        self.saved=locations.searches()
        locations.restore(self)
    def snapshot(self):
        # Selection stays within a page. The login session owns the clipboard.
        return dict(path=self.path,prev=self.prev.copy(),next=self.next.copy(),query=self.query,
                    grid=self.grid,hidden=self.hidden,sort=self.sort,reverse=self.reverse,number=self.number)
    def switch(self,index,close=False):
        if not 0<=index<len(self.tabs): return
        self.tabs[self.tab]=self.snapshot()
        if close:
            if len(self.tabs)==1: return
            self.tabs.pop(index)
            if index!=self.tab:
                self.tab-=int(index<self.tab)
                return
            index=min(index,len(self.tabs)-1)
        self.tab=index
        state=self.tabs[index].copy()
        path=state.pop('path')
        self.stop.set()
        try: self.visit(path,False)
        except (OSError,ValueError):
            self.visit(HOME,False)
            self.prev,self.next=[],[]
            self.sheet('Folder unavailable','Opened Home instead.')
            return
        self.__dict__.update(state)
    def new_tab(self,folder=None):
        if len(self.tabs)>=6: raise ValueError('Close a tab first. Files supports six tabs per window.')
        if folder and (not allowed(folder) or not folder.is_dir()): raise ValueError('Choose a folder.')
        self.tabs.append(self.snapshot())
        self.switch(len(self.tabs)-1)
        if folder: self.visit(folder)
    def location(self,text):
        text=text.strip()
        if not text: raise ValueError('Enter a folder path.')
        if text=='~' or text.startswith('~/'): p=HOME/text[2:]
        elif text=='Mac' or text.startswith('Mac/'): p=SHARE/text[4:]
        else: p=self.path/text
        if '..' in p.parts: raise ValueError('Use Up or enter a complete folder path.')
        self.visit(p)
    def shutdown(self):
        self.stop.set()
        try: locations.store_tabs(self)
        except (OSError,RuntimeError,ValueError): pass
    @property
    def heading(self):
        if self.page==7: return 'Trash'
        if self.page==6 and self.path==SHARE: return 'Mac folder'
        return 'Home' if self.path==HOME else self.path.name
    def visit(self,p,record=True):
        if p!=BIN and (not allowed(p) or not p.is_dir()): raise ValueError('This folder isn’t available.')
        if record and self.path!=p:
            self.prev.append(self.path)
            self.next.clear()
        self.path=p
        self.page=next((i for i,base in self.places.items() if p.is_relative_to(base) and base!=HOME),5)
        self.query=''
        self.number=1
        self.selected=0
        self.cache=None
    def load(self):
        key=(self.path,self.query,self.hidden)
        if self.cache!=key:
            self.stop.set()
            self.stop=threading.Event()
            self.cache=key
            self.entries=[]
            self.busy=False
            self.limited=False
            self.pending=None
            if self.page==7:
                for area in BIN.iterdir():
                    try:
                        p=area/'item'
                        name=Path((area/'location').read_text()).name
                        if fold(self.query) not in fold(name): continue
                        self.entries.append((p,name,p.lstat(),'folder' if p.is_dir() else 'file',20 if p.is_dir() else 8,1))
                    except OSError: continue
            elif self.query:
                self.busy=True
                def find(stop):
                    try: result=scan(*key,stop)
                    except OSError: result=([],True)
                    if not stop.is_set(): self.pending=(stop,result)
                threading.Thread(target=find,args=(self.stop,),daemon=True).start()
            else:
                self.entries,self.limited=scan(*key,self.stop)
        if self.pending and self.pending[0] is self.stop:
            self.entries,self.limited=self.pending[1]
            self.pending=None
            self.busy=False
        order=(self.sort,self.reverse,self.prefs[41],bool(self.query))
        if getattr(self,'ordered',None) is self.entries and self.order==order: return
        self.order=order
        self.ordered=self.entries
        self.entries.sort(key=lambda e:(fold(e[1]),e[2].st_mtime,e[2].st_size,e[3])[self.sort],reverse=self.reverse)
        if self.prefs[41]: self.entries.sort(key=lambda e:e[3]!='folder')
        if self.query: self.entries.sort(key=lambda e:-e[5])
    def body(self):
        self.load()
        base=SHARE if self.page==6 else HOME
        self.crumbs=[] if self.page==7 else [base]+[p for p in reversed([self.path,*self.path.parents]) if p!=base and p.is_relative_to(base)]
        self.crumbs=self.crumbs[-3:]
        self.tabs[self.tab]=self.snapshot()
        out=[row('tab',i,20,'Trash' if t['path']==BIN else 'Home' if t['path']==HOME else
                 'Mac folder' if t['path']==SHARE else t['path'].name[:36],str(t['path']),int(i==self.tab))
             for i,t in enumerate(self.tabs)]
        self.saved=locations.searches()
        out.extend(row('saved',i,40,q,str(p)) for i,(p,q) in enumerate(self.saved))
        if self.query.strip() and self.page<6:
            out.append(row('bookmark',value=int((self.path,self.query) in self.saved)))
        out.append(row('navigation',self.tab,len(self.tabs),str(self.path),str(self.sort),int(self.reverse),
                       str(int(bool(self.prev))),str(int(bool(self.next)))))
        out+=[row('path',i,title=('Mac folder' if p==SHARE else 'Home' if p==HOME else p.name[:23])+'  ›') for i,p in enumerate(self.crumbs)]
        if self.page==7: out.append(row('path',0,title='Trash'))
        def format_file(index,entry):
            _,name,st,kind,badge,_=entry
            stamp=datetime.datetime.fromtimestamp(st.st_mtime).strftime('%d %b %Y, %H:%M')
            return row('file',index,badge,name,stamp,0,'—' if kind=='folder' else size(st.st_size),kind.title())
        total=len(self.entries)
        if not total: out.append(row('note',title='Searching…' if self.busy else 'No results' if self.query else 'This folder is empty.'))
        else: out.extend(page_rows(self.entries,self.number,render=format_file))
        self.status=f'{total} item'+('s' if total!=1 else '')+('   ·   Result limit reached' if self.limited else '')
        if self.page==6: self.status+='   ·   Read only'
        elif self.page!=7: self.status+=f'   ·   {size(shutil.disk_usage(HOME).free)} available'
        if self.hidden: self.status+='   ·   Hidden files visible'
        if self.clip:
            self.status+=f'   ·   {len(self.clip)} copied'
        if self.notice:
            out.append(row('notice',title=self.notice))
            self.notice=""
        return out
    def refresh(self):
        self.selected=0
        self.cache=None
        self.number=1
    def make(self,name,folder=True):
        p=self.path/valid(name)
        if self.page>=6 or not allowed(p) or not p.is_relative_to(HOME): raise ValueError('Read-only location.')
        if folder: p.mkdir()
        else: p.touch(exist_ok=False)
        self.refresh()
    def edit(self,p):
        read_small(p)
        spawn('cove-editor',p)
    def open(self,p,kind):
        if kind=='folder': self.visit(p)
        else: open_file(p,kind)
    def menu(self):
        self.sheet(self.heading,'Select an action')
        if 0<self.selected<=len(self.entries):
            if self.page!=7 and self.entries[self.selected-1][3]=='folder':
                self.dialog.append(row('action',118,title='Open in New Tab',hint='Ctrl+Return'))
            for n in self.nodes:
                if n.kind=='action' and (self.page<6 or (self.page==6 and n.id in (26,27,29)) or (self.page==7 and n.id==25)): self.dialog.append(row('action',n.id,title=n.title,hint=n.hint))
        if self.page<6:
            for cmd,title in [(15,'New Folder…'),(108,'New File…'),(16,'Terminal Here')]+([(24,'Paste')] if self.clip or file_clipboard.available() else []):
                self.dialog.append(row('action',cmd,title=title))
        self.dialog.append(row('action',116,title='Go to Folder…',hint='Ctrl+L'))
        self.dialog.append(row('action',112,title='New Tab',hint='Ctrl+T'))
        self.dialog.append(row('action',23,title='Hide Hidden Files' if self.hidden else 'Show Hidden Files',hint='Ctrl+H'))
        self.dialog.append(row('action',60,title='Refresh',hint='F5'))
    def respond(self,cmd,num,text):
        if cmd in (124,125,126,127):
            import chooser
            try:
                old = self.chooser if self.dialog else None
                self.clear()
                self.chooser=None
                if cmd==126:
                    if not old: raise ValueError('This picker has closed.')
                    old.pick(num)
                    if self.dialog: self.chooser=old
                elif cmd==127:
                    self.chooser=chooser.Chooser(self)
                else:
                    selection=chooser.selection(self,text)
                    if cmd==124:
                        self.clip=file_clipboard.store(selection)
                        self.notice=f'Copied {len(selection)} files to the clipboard'
                    else: self.chooser=chooser.Chooser(self,selection,num)
            except (OSError,ValueError,IndexError,RuntimeError) as error:
                self.sheet('Couldn’t complete the action',str(error))
            return self.frame()
        if cmd not in (0,90): self.chooser=None
        return super().respond(cmd,num,text)

    def action(self,cmd,n):
        if cmd==90: return
        if cmd==119:
            locations.toggle(self.path,self.query)
            return
        if cmd==132:
            spawn('cove-files','--folder',str(self.path if self.page<6 else PROJECTS))
            return
        if cmd==120:
            if 0<=n<len(self.saved):
                path,q=self.saved[n]
                self.visit(path)
                self.query=q
            return
        if cmd==112: self.new_tab(); return
        if cmd in (113,114): self.switch(n,cmd==114); return
        if cmd==115: self.switch((self.tab+1)%len(self.tabs)); return
        if cmd==121:
            self.sheet('Files shortcuts','Keyboard navigation',[
                'Ctrl+T    New tab                      Ctrl+W    Close tab',
                'Ctrl+Tab    Next tab                Ctrl+Shift+Tab    Previous tab',
                'Ctrl+K    Commands              Ctrl+O    Open a file',
                'Shift+click    Range               Ctrl+click    Toggle item',
                'Ctrl+Shift+N    New Files window',
                'Ctrl+A    Select page               Ctrl+Shift+C    Copy to folder',
                'Drag files to a folder and choose Copy Here to confirm.',
                'Ctrl+L    Go to folder              Ctrl+Return    Folder in new tab',
                'Ctrl+Left / Right / Up    Back, forward or enclosing folder',
                'Ctrl+1 / 2    Icons or list         Space    Quick Look',
                'Ctrl+F    Search                      Ctrl+Shift+S    Save or remove search',
                'Ctrl+N    New folder                F2    Rename',
                'Ctrl+I    Get Info                     Ctrl+H    Show hidden files',
                'Ctrl+C / V    Copy or paste      Delete    Move to Trash',
                'Ctrl+Shift+P    Toggle the inspector in a wide window',
                'Ctrl+Shift+R    Speak the selection or stop speaking',
                'Ctrl+K    Commands                  Ctrl+O    Open a file',
                'Ctrl+A    Select this page          Shift+click    Range',
                'Ctrl+click    Toggle                   Ctrl+Shift+C    Copy to folder',
                'F5    Refresh                          Escape    Dismiss'])
            return
        if cmd==116:
            self.sheet('Go to Folder','Use ~/Projects, an absolute path or a folder here.',
                       action='Go',confirm=self.location,edit='')
            return
        if cmd==117: self.switch((self.tab-1)%len(self.tabs)); return
        if cmd in range(1,8):
            if cmd==6 and not SHARE.is_dir():
                self.sheet('Share a Mac folder','Choose Cove VM → Share Mac Folder Read-Only… on the Mac.'); return
            self.visit(self.places[cmd]); return
        if cmd in (10,11):
            stack,other=(self.prev,self.next) if cmd==10 else (self.next,self.prev)
            if stack:
                prior=self.path
                self.visit(stack[-1],False)
                stack.pop()
                other.append(prior)
            return
        if cmd==12:
            if self.path not in (HOME,SHARE,BIN): self.visit(self.path.parent)
            return
        if cmd in (13,14):
            self.grid=cmd==14
            return
        if cmd==105:
            if self.crumbs: self.visit(self.crumbs[n])
            return
        if cmd==109:
            self.sheet('Search this folder','Search also looks in subfolders.',[
                'ext:csv,tsv      Match either extension','kind:code      Find source files','last:7d      Changed in the last week',
                'size>2mb      Larger than 2 MB','glob:*.py      Match a pattern','text:"solar"      Find a phrase in small text files',
                'Use a minus sign to exclude a term. Combine terms with spaces.',
                'Search skips links and checks up to 12,000 entries. Text search reads up to 256 KiB per file.',
                'Double-click to open. Right-click for actions. Press Space for Quick Look.'])
            return
        if cmd==60: self.refresh(); return
        if cmd==23: self.hidden=not self.hidden; self.refresh(); return
        if cmd==102 and n<4:
            self.reverse=not self.reverse if self.sort==n else n in (1,2)
            self.sort=n
            self.selected=0
            self.number=1
            return
        if cmd in (106,107):
            self.selected=min(len(self.entries),max(1,n+(1 if cmd==106 else -1)))
            self.number=max(1,(self.selected-1)//50+1)
            return
        if cmd in (17,101): self.selected=n; self.menu(); return
        if self.page==6 and cmd in (15,16,20,21,22,24,28,108):
            raise ValueError('Mac folder is read only. Copy the file into Projects first.')
        if cmd in (15,108,16,24):
            if self.page>=6 or not allowed(self.path): raise ValueError('Read-only location.')
            if cmd==16: spawn('cove-terminal','--here',cwd=self.path)
            elif cmd==24:
                from chooser import copy_batch
                sources=file_clipboard.load(self.clip)
                if not sources: raise ValueError('Copy a file first.')
                copy_batch(self,sources,self.path,self.path.lstat())
            else: self.sheet('New folder' if cmd==15 else 'New file',self.heading,action='Create',confirm=lambda name:self.make(name,cmd==15),edit='')
            return
        if not n or n>len(self.entries): return
        p,name,st,kind,_,_=self.entries[n-1]
        self.selected=n
        if self.page==7:
            if cmd in (100,25): put_back(p); self.refresh()
            return
        if not allowed(p) or not p.exists() or (p.stat().st_dev,p.stat().st_ino)!=(st.st_dev,st.st_ino):
            self.refresh(); raise ValueError('The file changed. Refresh the folder.')
        if cmd==118: self.new_tab(p); return
        if cmd==100: self.open(p,kind); return
        if lib.ck_event(1,cmd,self.page)<0: raise ValueError('Unavailable in this location.')
        if cmd==26 or cmd==29:
            if cmd==26 and kind=='document' and p.suffix.lower()!='.pdf': self.open(p,kind); return
            if cmd==26 and kind!='folder':
                spawn('cove-preview',p)
            else: self.sheet(name,str(p.parent),['Kind   '+kind.title(),'Size   '+size(st.st_size),'Modified   '+time.ctime(st.st_mtime)])
        elif cmd==28: self.edit(p)
        elif cmd==27:
            if kind=='folder': raise ValueError('Copy individual files here. Linux Files supports folder copies.')
            from chooser import checked
            self.clip=file_clipboard.store([(checked(p,st,False),st)])
            self.notice='Copied '+p.name
        elif cmd==21:
            copy_regular(p,p.with_name(duplicate_name(p))); self.refresh()
        elif cmd==20:
            def rename(name):
                dest=p.with_name(valid(name))
                if p!=dest: move_new(p,dest)
                self.refresh()
            self.sheet('Rename',name,action='Rename',confirm=rename,edit=name)
        elif cmd==22:
            def remove(_):
                trash(p)
                self.refresh()
            self.sheet('Move to Trash?',name,['You can restore this item from Trash.'],action='Move to Trash',confirm=remove)
