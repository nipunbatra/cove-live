"""Adapters for one unprivileged Blood window. No network listener."""
from pathlib import Path
import os, io, time, subprocess, tempfile, signal, struct
from core import HOME, HERE, CONFIG, SHARE, PROJECTS, read_settings, atomic
from session import row, size, spawn

class Service:
    x=y=0
    page=1
    heading=status=query=''
    card=row('options4')
    icons={}
    closed=False
    interval=0.4
    next_tick=0
    def __init__(self,app,title,w,h):
        self.app,self.title,self.w,self.h=app,title,w,h
        self.prefs=read_settings()
        self.previous=b''
    def body(self): return []
    def respond(self,cmd,num,text):
        now=time.monotonic()
        if cmd==90 and now<self.next_tick: return b'='
        self.next_tick=now+self.interval
        if cmd and cmd!=90: self.action(cmd,num,text)
        if self.closed: return b'!'
        data=self.body()
        if self.closed: return b'!'
        head=[row('window',self.app,0,self.title,'',self.page,self.heading,self.status),
              row('theme',self.prefs[30],self.prefs[31],'',self.query),
              row('geometry',self.w,self.h,self.x,self.y),self.card]
        packet=('\n'.join(head+data)).encode()
        if len(packet)>65536: packet=packet[:65536].rsplit(b'\n',1)[0]
        if cmd==90 and self.previous==packet: return b'='
        self.previous=packet
        return packet

def regular(path):
    p=Path(path).expanduser().absolute()
    if p.is_symlink() or not p.is_file(): raise ValueError('Choose a regular file.')
    return p.resolve(strict=True)

class Editor(Service):
    def __init__(self,args):
        super().__init__(10,'Text Editor',820,542)
        self.path=None
        self.source=b''
        self.heading='Untitled.txt'
        self.folder=PROJECTS
        self.status='~/Projects   ·   Ctrl+S to save'
        if args:
            try:
                p=regular(args[0])
                if p.stat().st_size>60000: raise ValueError('Over 60 KB. Open with Mousepad.')
                data=p.read_bytes()
                if b'\0' in data: raise ValueError('This is a binary file.')
                data.decode('utf-8')
                self.source=data
                self.path=p
                self.heading=p.name
                if p.is_relative_to(HOME) and p.stat().st_nlink==1:
                    self.folder=p.parent
                    self.status='~/'+str(p.relative_to(HOME))
                else: self.status='Read only   ·   Save a copy in Projects'
            except (OSError,ValueError) as e: self.status=str(e)
    def body(self):
        can_run=bool(self.path and self.path.suffix=='.py' and self.path.is_relative_to(PROJECTS))
        self.card=row('options4',int(can_run),value=int(self.status.startswith('Saved   ·')))
        return []
    def save(self,name,content):
        if not name.strip() or name.startswith('.') or '/' in name or any(ord(c)<32 for c in name):
            raise ValueError('Enter a visible filename without slashes.')
        if len(content.encode())>60000: raise ValueError('Maximum 60,000 bytes.')
        if self.folder.resolve()!=self.folder or not self.folder.is_relative_to(HOME):
            raise ValueError('Choose a folder inside Home.')
        dest=self.folder/name
        if dest==self.path:
            if dest.is_symlink() or not dest.is_file() or dest.stat().st_nlink!=1 or dest.read_bytes()!=self.source:
                raise ValueError('File changed on disk. Change the name to save a copy.')
            if not os.access(dest,os.W_OK): raise ValueError('Read only. Save a copy instead.')
            mode=dest.stat().st_mode & 0o777
            atomic(dest,content)
            dest.chmod(mode)
        else:
            fd,tmp=tempfile.mkstemp(dir=self.folder)
            try:
                with os.fdopen(fd,'wb') as f:
                    f.write(content.encode())
                    f.flush()
                    os.fsync(f.fileno())
                os.link(tmp,dest)
            except FileExistsError: raise ValueError('Name already in use. Try another name.')
            finally: Path(tmp).unlink(missing_ok=True)
        self.path=dest
        self.heading=name
        self.source=content.encode()
        self.status='Saved   ·   ~/'+str(dest.relative_to(HOME))
    def action(self,cmd,num,text):
        self.card=row('options4')
        if cmd==213: spawn('cove-files')
        elif cmd==215 and self.path and self.path.suffix=='.py' and self.path.is_relative_to(PROJECTS):
            import sys
            sys.path.insert(0,str(HERE.parent))
            from workspace import read
            key=str(self.path.relative_to(PROJECTS))
            try:
                data=read(PROJECTS,key)
                if data['text'].encode()!=self.source: raise ValueError('File changed. Reopen before running.')
                spawn('cove-terminal','-e','cove-run',key,data['version'])
            except (OSError,ValueError) as e: self.status=str(e)
        elif cmd==214:
            target=PROJECTS/('Recovered-'+str(time.time_ns())+'.txt')
            atomic(target,text)
            spawn('notify-send','-a','Text Editor','Draft saved','Projects / '+target.name)
        elif cmd==210:
            try:
                self.save(*text.split('\n',1))
                self.card=row('options4',value=1)
            except (OSError,ValueError) as e: self.status=str(e)

class Preview(Service):
    formats={'.png','.jpg','.jpeg','.gif','.bmp','.webp','.tiff','.tif'}
    def __init__(self,args):
        super().__init__(9,'Preview',830,563)
        self.zoom=0
        self.pixels=b''
        self.items=[]
        self.index=0
        self.pdf=0
        self.total=0
        try:
            path=regular(args[0]) if args else HERE/'wallpapers'/'pacific.webp'
            self.items=[path]
            if path.suffix.lower() in self.formats:
                siblings=sorted(p for p in path.parent.iterdir() if p.suffix.lower() in self.formats and
                    not p.name.startswith('.') and not p.is_symlink() and p.is_file())
                if path in siblings: self.items=siblings
                self.index=self.items.index(path)
            self.load()
        except (OSError,ValueError) as e: self.status=str(e)
    def load(self):
        from PIL import Image,ImageOps
        self.lines=[]
        self.pixels=b''
        self.card=row('options4')
        self.zoom=0
        self.page+=1
        path=self.items[self.index]
        self.heading=path.name
        try:
            length=path.stat().st_size
            ext=path.suffix.lower()
            info=f'{self.index+1} of {len(self.items)}'
            if ext=='.pdf':
                if not self.total:
                    output=subprocess.check_output(['pdfinfo',str(path)],timeout=5,env=dict(os.environ,LC_ALL='C'))
                    self.total=int(next(x for x in output.splitlines() if x.startswith(b'Pages:')).split()[1])
                self.pdf=max(1,min(self.total,self.pdf))
                raw=subprocess.check_output(['pdftoppm','-singlefile','-scale-to','1200','-png','-f',str(self.pdf),str(path)],timeout=12)
                pic=Image.open(io.BytesIO(raw))
                info=f'Page {self.pdf} of {self.total}'
            elif ext in self.formats:
                if length>60000000: raise ValueError('Use Ristretto for images above 60 MB.')
                pic=Image.open(path)
                if pic.width*pic.height>36000000: raise ValueError('Use Ristretto for images above 36 MP.')
            else:
                with path.open('rb') as f: content=f.read(45000)
                if b'\0' in content: raise ValueError('Unsupported file type.')
                chunks=content.decode('utf8',errors='replace').splitlines()
                self.lines=[row('line',title=l[:300] or ' ') for l in chunks[:160]]
                self.status=f'{size(length)}    ·    Text preview, up to 160 lines'
                return
            with pic:
                frame=ImageOps.exif_transpose(pic)
                self.status=f'{info}     ·     {frame.width} × {frame.height}     ·     {size(length)}'
                frame.thumbnail((1350,1200),Image.Resampling.LANCZOS)
                self.pixels=frame.convert('RGBA').tobytes()
                self.width,self.height=frame.size
                self.set_zoom(0)
        except (ValueError,StopIteration,Image.DecompressionBombError,subprocess.SubprocessError,OSError) as e:
            self.status='Can’t display this file'
            self.lines=[row('line',title=str(e))]
    def set_zoom(self,n):
        self.zoom=n
        self.card=row('options4',self.width,self.height,value=n)
    def body(self): return getattr(self,'lines',[])
    def action(self,cmd,num,text):
        if cmd==190: spawn('cove-files')
        elif cmd in (191,192) and self.items:
            delta=1 if cmd==192 else -1
            if self.total: self.pdf+=delta
            else: self.index=(self.index+delta)%len(self.items)
            self.load()
        elif self.pixels and cmd in (193,194,195):
            base=self.zoom or min(100,round(min(790/self.width,440/self.height)*100))
            self.set_zoom(0 if cmd==195 else max(10,min(200,base+(20 if cmd==194 else -20))))

SPECIAL={201:b'\x1b[D',202:b'\x1b[C',203:b'\x1b[A',204:b'\x1b[B',205:b'\x1b[H',
         206:b'\x1b[F',207:b'\x1b[3~',208:b'\x1b[5~',209:b'\x1b[6~'}
SPECIAL.update({221+i:b'\x1b'+s for i,s in enumerate((b'OP',b'OQ',b'OR',b'OS',b'[15~',b'[17~',b'[18~',b'[19~',b'[20~',b'[21~',b'[23~',b'[24~'))})
class Terminal(Service):
    interval=0
    source=b''
    def __init__(self,args):
        import pty,pyte
        super().__init__(8,'Terminal',845,522)
        self.screen=pyte.HistoryScreen(88,23,history=2500,ratio=.33)
        self.stream=pyte.ByteStream(self.screen)
        here=args[:1]==['--here']
        if here: args=args[1:]
        cmd=args[1:] if args[:1]==['-e'] and len(args)>1 else ['/bin/bash','-i']
        self.heading=Path(cmd[0]).name
        self.pid,self.fd=pty.fork()
        if not self.pid:
            try:
                if not here: os.chdir(PROJECTS if PROJECTS.is_dir() else HOME)
                os.environ.update(TERM='xterm-256color',COLORTERM='truecolor')
                os.execvp(cmd[0],cmd)
            except OSError as e:
                os.write(2,str(e).encode())
                os._exit(1)
        os.set_blocking(self.fd,False)
        self.pending=b''
        self.resize(88,23)
    def resize(self,cols,lines):
        import termios,fcntl
        cols=min(260,max(12,cols))
        lines=min(85,max(4,lines))
        # pyte normally drops the top rows on every vertical shrink.
        # Trim unused rows below the prompt before scrolling the cursor.
        screen=self.screen
        if lines<screen.lines:
            used=max(lines,screen.cursor.y+1)
            while used<screen.lines and not screen.display[-1].strip():
                screen.buffer.pop(screen.lines-1,None)
                screen.lines-=1
            shift=screen.lines-lines
            cursor=screen.cursor.y
            screen.resize(lines,cols)
            screen.cursor.y=max(0,min(lines-1,cursor-shift))
            screen.set_margins()
        else: screen.resize(lines,cols)
        screen.cursor.x=min(screen.cursor.x,cols-1)
        screen.dirty.update(range(lines))
        fcntl.ioctl(self.fd,termios.TIOCSWINSZ,struct.pack('HHHH',lines,cols,0,0))
        self.status=f'{cols} × {lines}     ·     Ctrl+Shift+C  Copy screen     Ctrl+Shift+V  Paste'
    def action(self,cmd,num,text):
        if cmd==185: spawn('cove-terminal'); return
        if cmd==181: self.resize(num,int(text)); return
        if cmd==184:
            if num==1: self.screen.prev_page()
            else: self.screen.next_page()
            return
        if cmd==180: chunk=SPECIAL.get(num,bytes([num%256])) if num else text.encode()
        elif cmd==182: chunk=chr(num).encode()
        elif cmd==183: chunk=bytes([num & 31])
        else: return
        if len(self.pending)<131072: self.pending+=chunk
    def body(self):
        try:
            if self.pending:
                try: self.pending=self.pending[os.write(self.fd,self.pending):]
                except BlockingIOError: pass
            for _ in range(8):
                block=os.read(self.fd,8192)
                if not block: self.closed=True; break
                self.stream.feed(block)
        except BlockingIOError: pass
        except OSError: self.closed=True
        if self.previous and not self.screen.dirty and self.cursor==(self.screen.cursor.x,self.screen.cursor.y):
            return self.data
        self.screen.dirty.clear()
        c=self.screen.cursor
        self.cursor=c.x,c.y
        lines=self.screen.display
        self.source='\n'.join(line.rstrip() for line in lines).rstrip().encode()[:64000].decode('utf8','ignore').encode()
        self.data=[]
        for i,t in enumerate(lines):
            cursor=i==c.y and not c.hidden
            left=t[:c.x] if cursor else t.rstrip()
            self.data.append(row('tty',i,int('@cove:' in left),left,t[c.x+1:].rstrip() if cursor else '',
                                 int(cursor),t[c.x:c.x+1]))
        return self.data
    def shutdown(self):
        os.close(self.fd)
        try: os.kill(self.pid,signal.SIGHUP)
        except ProcessLookupError: pass
        os.waitpid(self.pid,os.WNOHANG)

def start(name,args):
    if name=='overview':
        from spaces import Spaces
        return Spaces()
    if name=='terminal': return Terminal(args)
    if name=='editor': return Editor(args)
    if name=='preview': return Preview(args)
    if name=='calc':
        calc=Service(15,'Calculator',348,484)
        if args: calc.query=args[0][:40]
        return calc
    if name in ('calendar','monitor'):
        from instruments import Calendar,Monitor
        if name=='monitor': return Monitor()
        calendar=Calendar()
        if args and len(args[0])==8 and args[0].isascii() and args[0].isdigit():
            calendar.action(1,int(args[0]),'')
        return calendar
    from panels import Panel
    return Panel(name,args)
