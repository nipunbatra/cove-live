"""One private file clipboard per login and guest home. Store references, never data."""
import json, os, stat
from pathlib import Path
from core import HOME, atomic

def record():
    # XDG_RUNTIME_DIR is private and is cleared on logout. Namespace disposable
    # application homes separately, including the X11 tests.
    root=Path(os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{os.getuid()}')
    try:
        info=root.lstat()
        if root.is_absolute() and stat.S_ISDIR(info.st_mode) and info.st_uid==os.getuid() and not info.st_mode&0o077:
            h=HOME.stat()
            return root/f'cove-copy-{h.st_dev}-{h.st_ino}.json'
    except OSError: pass
    return None

def available():
    path=record()
    return bool(path and path.is_file())

def encode(entries):
    if not 1<=len(entries)<=50: raise ValueError('Select up to 50 files.')
    return [(str(p),st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns) for p,st in entries]

def store(entries):
    data=encode(entries)
    dest=record()
    if dest: atomic(dest,json.dumps(data))
    return data

def load(local=None):
    from files import allowed
    src=record()
    if src:
        try:
            with os.fdopen(os.open(src,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
                info=os.fstat(f.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_size>1048576 or info.st_uid!=os.getuid():
                    raise ValueError('Copy the selection again.')
                local=json.load(f)
        except FileNotFoundError: return []
        except (ValueError,RecursionError) as exc: raise ValueError('Copy the selection again.') from exc
    if local is None: return []
    if not isinstance(local,list) or not 1<=len(local)<=50:
        raise ValueError('Invalid file clipboard.')
    result=[]
    for item in local:
        if not isinstance(item,(list,tuple)) or len(item)!=5 or type(item[0]) is not str or not all(type(n) is int for n in item[1:]):
            raise ValueError('Invalid file reference.')
        path=Path(item[0])
        if not allowed(path): raise ValueError('Unavailable source. Copy the file again.')
        info=path.lstat()
        if not stat.S_ISREG(info.st_mode) or list(encode([(path,info)])[0])!=list(item):
            raise ValueError('Source changed. Copy the file again.')
        result.append((path,info))
    return result
