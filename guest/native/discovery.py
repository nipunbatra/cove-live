"""Bounded, cancelable sources for Applications. Never execute a query as a command."""
import sqlite3
import threading
from dataclasses import dataclass
from core import CONFIG, HOME, fold, draw
from files import scan, allowed, open_file
from session import spawn

@dataclass(frozen=True)
class Match:
    section:str
    title:str
    detail:str
    icon:int
    target:object

def parts(text):
    raw=fold(text).strip()
    category,sep,term=raw.partition(':')
    if sep and category in ('app','file','setting','event'): return category,term.strip()
    return '',raw

def preferences(q):
    for page in range(1,7):
        nodes=draw(2,page)
        title=next(n.title for n in nodes if n.kind=='nav' and n.id==page)
        labels=[title]+[n.title for n in nodes if n.kind not in ('window','sidebar','nav','group')]
        for name in labels:
            if name and q in fold(name):
                yield Match('Settings',name,'System Settings  /  '+title,60,page)
                break

def agenda(q,db=CONFIG/'calendar.db'):
    if not db.is_file(): return
    try:
        conn=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True,timeout=.1)
        try:
            for date,title in conn.execute('SELECT day,title FROM event ORDER BY day DESC LIMIT 2000'):
                if q in fold(title):
                    yield Match('Calendar',title,f'{date//10000}-{date//100%100:02}-{date%100:02}',61,date)
        finally: conn.close()
    except sqlite3.Error: return

def file_hit(entry,root):
    from files import KINDS, BADGES
    path,name,st,kind,_,_=entry
    detail='~/'+str(path.parent.relative_to(root)) if path.parent!=root else 'Home'
    return Match('Folder' if kind=='folder' else 'File',name,detail,62 if kind=='folder' else BADGES[KINDS.index(kind)],
                 (path,kind,st.st_dev,st.st_ino))

def file_results(query,stop,root=HOME,progress=None):
    from path_index import candidates
    from files import rank,lib,text_call,KINDS
    import stat
    pool=candidates(query,stop) if root==HOME else None
    if pool is None:
        emit=(lambda entry: progress(file_hit(entry,root))) if progress else None
        data,limited=scan(root,query,False,stop,emit)
    else:
        paths,limited=pool
        data=[]
        for path in paths:
            if stop.is_set(): return [],False
            try: info=path.lstat()
            except OSError: continue
            if stat.S_ISDIR(info.st_mode): kind='folder'
            elif stat.S_ISREG(info.st_mode): kind=KINDS[text_call(lib.ck_kind,path.suffix[1:].lower())]
            else: continue
            score=rank(fold(query).strip(),path,info,kind,[])
            if score: data.append((path,path.name,info,kind,0,score))
            if len(data)>=3000:
                limited=True
                break
    data.sort(key=lambda r:(-r[5],len(r[0].parts),fold(r[1])))
    return [file_hit(entry,root) for entry in data[:40]],limited or len(data)>40

def open_match(hit,reveal=False):
    if hit.section=='Settings': spawn('cove-settings',str(hit.target))
    elif hit.section=='Calendar': spawn('cove-calendar',str(hit.target))
    elif hit.section in ('File','Folder'):
        path,kind,dev,ino=hit.target
        if not allowed(path) or not path.is_relative_to(HOME): raise ValueError('Unavailable file.')
        st=path.stat()
        if (dev,ino)!=(st.st_dev,st.st_ino): raise ValueError('File changed.')
        if reveal or kind=='folder':
            spawn('cove-files','--folder',str(path.parent if reveal else path))
        else: open_file(path,kind)

class Discovery:
    def __init__(self):
        self.stop=threading.Event()
        self.query=None
        self.matches=[]
        self.pending=False
        self.limited=False
        self.lock=threading.Lock()
    def cancel(self):
        with self.lock:
            self.stop.set()
            self.pending=False
            self.query=None
            self.matches=[]
    def begin(self,text,apps,slots,pinned):
        if text==self.query: return
        self.cancel()
        self.stop=stop=threading.Event()
        self.query=text
        self.limited=False
        scope,q=parts(text)
        if scope in ('','app'):
            for key in apps:
                if key in ('trash','cove-launcher'): continue
                title=apps[key][0]
                if q in fold(title+' '+key):
                    self.matches.append(Match('Application',title,'In Dock' if key in pinned else 'Open application',slots.get(key,0),key))
            self.matches.sort(key=lambda hit:(not fold(hit.title).startswith(q),fold(hit.title)))
            self.matches=self.matches[:30]
        if scope in ('','setting'): self.matches.extend(preferences(q))
        self.pending=scope!='app'
        if not self.pending: return
        def collect():
            if stop.wait(.085): return
            hits=[]
            limited=False
            if scope in ('','event'):
                for item in agenda(q):
                    hits.append(item)
                    if len(hits)==8: break
            # Keep the target under the cursor stable while the scan finishes.
            with self.lock:
                if stop.is_set(): return
                self.matches.extend(hits)
            sent=set()
            def publish(hit):
                with self.lock:
                    if not stop.is_set() and len(sent)<40 and hit.target not in sent:
                        self.matches.append(hit)
                        sent.add(hit.target)
            if q and scope in ('','file'):
                try:
                    results,limited=file_results(q,stop,HOME,publish)
                    for hit in results: publish(hit)
                except OSError: limited=True
            with self.lock:
                if not stop.is_set():
                    self.pending=False
                    self.limited=limited
        threading.Thread(target=collect,daemon=True).start()
    def snapshot(self):
        with self.lock: return self.matches.copy(),self.pending,self.limited
