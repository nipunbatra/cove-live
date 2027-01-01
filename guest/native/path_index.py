"""A disposable index of visible guest filenames. All final ranking stays in Blood."""
from pathlib import Path
import os, re, sqlite3, stat, tempfile
from core import CONFIG, HOME, fold, read_settings

DB=CONFIG/'names.db'
BUDGET=12000

def clear():
    DB.unlink(missing_ok=True)

def stamp(path):
    info=path.lstat()
    if not stat.S_ISDIR(info.st_mode) or not os.access(path,os.R_OK|os.X_OK):
        raise OSError('Unavailable directory')
    return f'{info.st_dev}-{info.st_ino}-{info.st_mtime_ns}-{info.st_ctime_ns}'

def inside(root,relative):
    path=root/relative
    return (not Path(relative).is_absolute() and not any(p.startswith('.') for p in Path(relative).parts)
            and path.resolve()==path and path.is_relative_to(root))

def fresh(db,root,stop):
    if db.execute('PRAGMA user_version').fetchone()[0]!=1: return False
    count=0
    for name,version in db.execute('SELECT path,version FROM dirs'):
        if stop.is_set() or not inside(root,name) or stamp(root/name)!=version: return False
        count+=1
    return count>0

def build(root,stop,store):
    store.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    fd,temp=tempfile.mkstemp(dir=store.parent,prefix='.names-')
    os.close(fd)
    db=None
    try:
        db=sqlite3.connect(temp)
        db.executescript('''PRAGMA journal_mode=MEMORY;
            CREATE TABLE dirs(path TEXT PRIMARY KEY,version TEXT);
            CREATE TABLE files(path TEXT, name TEXT, ext TEXT);
            CREATE INDEX by_ext ON files(ext);''')
        count=0
        stack=[root]
        while stack and count<BUDGET:
            if stop.is_set(): return False
            folder=stack.pop()
            if folder.resolve()!=folder: continue
            try:
                version=stamp(folder)
                with os.scandir(folder) as entries:
                    for entry in entries:
                        if stop.is_set(): return False
                        if count>=BUDGET: break
                        name=entry.name
                        if name.startswith('.') or not name.isprintable() or entry.is_symlink(): continue
                        path=Path(entry.path)
                        if entry.is_dir(follow_symlinks=False):
                            if not os.path.ismount(path): stack.append(path)
                        elif not entry.is_file(follow_symlinks=False): continue
                        db.execute('INSERT INTO files VALUES (?,?,?)',
                                   (str(path.relative_to(root)),fold(name),fold(path.suffix[1:])))
                        count+=1
                db.execute('INSERT INTO dirs VALUES (?,?)',(str(folder.relative_to(root)),version))
            except PermissionError: continue
        db.execute('PRAGMA user_version=1')
        db.commit()
        db.close()
        if stop.is_set() or not read_settings()[55]: return False
        os.replace(temp,store)
        if not read_settings()[55]:
            store.unlink(missing_ok=True)
            return False
        return True
    finally:
        if db is not None: db.close()
        Path(temp).unlink(missing_ok=True)

def candidates(query,stop,root=HOME,store=None):
    """Return None for the live scanner on complex queries, failures and disabled indexing."""
    store=store or DB
    q=fold(query).strip()
    if re.fullmatch(r'ext:[a-z0-9_]{1,24}',q):
        condition,key='ext = ?',q[4:]
    elif re.fullmatch(r'[a-z0-9_][a-z0-9_.-]{0,31}',q):
        # The subsequence prefilter is a superset of the Blood fuzzy matcher.
        condition,key='name GLOB ?','*'+'*'.join(q)+'*'
    else: return
    if stop.is_set() or not read_settings()[55]: return
    try:
        for attempt in range(2):
            if store.is_file() and not store.is_symlink():
                try:
                    db=sqlite3.connect(store.as_uri()+'?mode=ro',uri=True,timeout=.1)
                    try:
                        if fresh(db,root,stop):
                            cap=db.execute('SELECT count(*) FROM files').fetchone()[0]>=BUDGET
                            paths=[]
                            for (name,) in db.execute('SELECT path FROM files WHERE '+condition,(key,)):
                                if stop.is_set(): return [],False
                                if inside(root,name): paths.append(root/name)
                            return paths,cap
                    finally: db.close()
                except (sqlite3.Error,OSError,ValueError,RuntimeError): pass
            if attempt or not build(root,stop,store): break
    except (OSError,sqlite3.Error,RuntimeError,ValueError): pass
    return None
