"""A single unprivileged session owns one private connection to a Blood window."""
import socket,struct,subprocess,os,sys,math,shutil
from pathlib import Path
from core import APPS,HOME,ASSETS,HERE,draw,lib,read_settings,fold

def safe(s):
    return str(s).replace('\x00','').replace('\t','  ').replace('\r',' ').replace('\n',' ').encode('utf8','replace').decode()[:420]

def row(kind,id=0,icon=0,title='',hint='',value=0,extra='',tail=''):
    return '\t'.join(map(safe,(kind,id,icon,title,hint,value,extra,tail)))

def size(n):
    for suffix in ('B','KB','MB','GB','TB'):
        if n<1024 or suffix=='TB': return f'{n:.0f} B' if suffix=='B' else f'{n:.1f} {suffix}'
        n/=1024

def spawn(*args,cwd=None):
    subprocess.Popen([str(a) for a in args],cwd=cwd,stdin=subprocess.DEVNULL,start_new_session=True)

def page_rows(data,n,per=50,render=None):
    total=max(1,math.ceil(len(data)/per))
    number=max(1,min(total,n))
    start=(number-1)*per
    result=list(data[start:start+per])
    if render: result=[render(i,item) for i,item in enumerate(result,start+1)]
    if total>1: result.append(row('pager',number,title=f'{number} of {total}',value=total))
    return result

class Session:
    def __init__(self,app,page):
        self.app=app
        self.page=page
        self.prefs=read_settings()
        self.status=''
        self.query=''
        self.grid=False
        self.busy=False
        self.dialog=None
        self.confirm=None
        self.selected=0
        self.number=1
        self.icons={17:'files.svg',18:'settings.svg',19:'store.svg',20:'folder.svg',
            24:'valley.jpg',25:'pacific.jpg',26:'summit.jpg'}
        for n in self.nodes:
            if n.kind=='nav': self.icons[n.id]=n.icon
    @property
    def nodes(self): return draw(self.app,self.page)
    @property
    def heading(self):
        return next((n.title for n in self.nodes if n.kind=='nav' and n.id==self.page),'Cove')
    def sheet(self,title,detail='',lines=(),action='',confirm=None,edit=None):
        self.confirm=confirm
        self.dialog=[row('dialog',title=title,hint=detail,value=int(edit is not None),extra=action,tail=edit or '')]
        self.dialog.extend(row('note',title=s) for s in list(lines)[:110])
    def clear(self):
        self.dialog=self.confirm=None
    def body(self): return []
    def frame(self):
        self.prefs=read_settings()
        nodes=self.nodes
        spec=nodes[0]
        body=self.dialog if self.dialog is not None else self.body()
        head=[row('window',self.app,0,spec.title,spec.hint,self.page,self.heading,self.status),
              row('theme',self.prefs[30],self.prefs[31],'wait' if self.busy else '',self.query,int(self.grid),self.selected)]
        head.extend(row(n.kind,n.id,n.id,n.title,n.hint) for n in nodes if n.kind in ('nav','sidebar'))
        frame='\n'.join(head+body).encode()
        if len(frame)>65536: raise ValueError('Too many results to display. Narrow your search.')
        return frame
    def respond(self,cmd,num,text):
        try:
            if cmd==92:
                cb=self.confirm
                self.clear()
                if cb: cb(text)
            elif cmd==93:
                if self.dialog is None: self.query=''
                self.clear()
            elif cmd in (91,111):
                self.query=(text if cmd==91 else '')[:180]
                self.selected=0
                self.number=1
            elif cmd in (103,104):
                self.number=max(1,self.number+(1 if cmd==104 else -1))
                self.selected=0
            elif cmd:
                if cmd!=90:
                    self.clear()
                    if 1<=cmd<=7:
                        self.query=''
                        self.selected=0
                        self.number=1
                self.action(cmd,num)
            return self.frame()
        except (OSError,ValueError,RuntimeError,KeyError,IndexError,subprocess.SubprocessError) as e:
            self.sheet('Couldn’t complete the action',str(e))
            return self.frame()

def read_exact(port,length):
    parts=bytearray()
    while len(parts)<length:
        b=port.recv(length-len(parts))
        if not b: raise EOFError
        parts.extend(b)
    return bytes(parts)

def speak(service,label):
    """Toggle off on repeat, and only keep one utterance alive per window."""
    previous=getattr(service,'speech',None)
    if previous is not None and previous.poll() is None:
        previous.terminate()
        if label==service.spoken: return
    service.spoken=label
    process=subprocess.Popen(['espeak-ng','--stdin','-s','165'],stdin=subprocess.PIPE,
                             stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    service.speech=process
    with process.stdin as pipe:
        pipe.write(safe(label).encode())

def serve(service,port):
    import time
    from core import PREFS
    next_style=0
    stamp=None
    while True:
        try:
            n,=struct.unpack('<I',read_exact(port,4))
            if n>65536: break
            msg=read_exact(port,n).decode()
            if msg=='style':
                result=b''
                now=time.monotonic()
                if now>=next_style:
                    next_style=now+.42
                    try: current=PREFS.stat().st_mtime_ns
                    except OSError: current=0
                    if current!=stamp:
                        stamp=current
                        p=read_settings()
                        service.prefs=p
                        if not p[56] and getattr(service,"access",None): service.access.close()
                        result=row('style',p[30],p[31],p[52],p[53],p[51],p[56]).encode()
            elif msg.startswith('access\n') and service.app==1:
                result=b''
                if service.prefs.get(56):
                    from access import Access
                    if not getattr(service,'access',None): service.access=Access(service.pid_ui)
                    try: service.access.publish(msg[6:])
                    except (OSError,subprocess.SubprocessError): service.access.close()
            elif msg.startswith('speak\t'):
                try:
                    speak(service,msg[6:])
                    result=b'ok'
                except OSError: result=b'unavailable'
            elif msg.startswith('frame:') and service.app in (1,2,3,6,7,8,9,10,14,15,16,17,18):
                from frame import dispatch
                dispatch(service,int(msg[6:]))
                result=b'ok'
            elif msg=='panel':
                service.prepare_panel()
                result=b'ok'
            elif msg.startswith('snapshot\t'):
                service.pixels=service.previews.get(int(msg.split('\t')[1]),b'')
                result=b'ok' if service.pixels else b''
            elif msg.startswith('chunk\t'):
                pos=int(msg.split('\t')[1])*65536
                result=service.pixels[pos:pos+65536]
            elif msg.startswith('scalar\t'):
                result=chr(int(msg.split('\t')[1])).encode()
            elif msg=='source': result=service.source
            elif msg.startswith('asset\t'):
                k=int(msg.split('\t')[1])
                from artwork import icon
                result=icon(service.icons.get(k,''),k,service.app==1)
            else:
                act,arg,s=msg.split('\t',2)
                result=service.respond(int(act),int(arg),s)
            port.sendall(struct.pack('<I',len(result))+result)
        except (EOFError,ConnectionError): break

def main():
    name=sys.argv[1]
    if name=='files':
        from files import Files
        service=Files(remember=len(sys.argv)==2)
    elif name=='settings':
        from preferences import Settings
        service=Settings()
    elif name=='software':
        from software import Software
        service=Software()
    else:
        from services import start
        service=start(name,sys.argv[2:])
    if name=='files' and len(sys.argv)>3 and sys.argv[2]=='--folder':
        try: service.visit(Path(sys.argv[3]))
        except (ValueError,OSError) as exc: service.sheet('Folder unavailable',str(exc))
    elif name in ('files','settings') and len(sys.argv)>2:
        service.action(int(sys.argv[2]),0)
    path=HERE/('cove-'+name)
    if not path.exists(): path=HERE/'cove'
    parent,child=socket.socketpair()
    with parent,child:
        env=dict(os.environ,COVE_SESSION_FD=str(child.fileno()),LD_LIBRARY_PATH=str(HERE),LP_NUM_THREADS='1' if name in ('dock','bar','widget','controls','toast','menu') else '2',MALLOC_ARENA_MAX='2')
        if name in ('bar','dock','widget'):
            # Keep large transient renderer buffers out of the long-lived panel heap.
            env.update(MALLOC_MMAP_THRESHOLD_='262144',MALLOC_TRIM_THRESHOLD_='524288')
        proc=subprocess.Popen([str(path)],pass_fds=(child.fileno(),),env=env)
        service.pid_ui=proc.pid
        child.close()
        if name in ('bar','dock','widget','menu','toast','controls'):
            import signal
            def finish(*_):
                if proc.poll() is None: proc.terminate()
            signal.signal(signal.SIGTERM,finish)
        try: serve(service,parent)
        finally:
            if getattr(service,'access',None): service.access.close()
            if hasattr(service,'speech') and service.speech.poll() is None: service.speech.terminate()
            if hasattr(service,'shutdown'): service.shutdown()
    return proc.wait()

if __name__=='__main__': sys.exit(main())
