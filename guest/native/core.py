"""Only the bounded CoveKit ABI and the user's local preferences live here."""
import ctypes as C
from dataclasses import dataclass
import json, os, tempfile, unicodedata, fcntl
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
CONFIG = HOME/'.config/cove'
PREFS = CONFIG/'settings.json'
STUDIO = CONFIG/'reveal-studio'
PROJECTS = HOME/'Projects'
SHARE = Path('/mnt/mac/Shared')
BIN = HOME/'.local/share/cove/trash'
ASSETS = HERE/'assets'
APPS = ('files','settings','software')
ACCENTS = ('#1477e8','#9957cb','#e83e88','#d74336','#de7516','#2c9d58','#727983')
DEFAULT = {30:0,31:0,32:4,33:52,34:1,35:0,36:0,37:0,38:0,39:0,40:0,41:1,51:0,52:0,53:0,54:0,55:1,56:0}
lib=C.CDLL(str(HERE/'libcovekit.so'))
U,I,S,L,D=C.c_uint32,C.c_int32,C.c_char_p,C.c_size_t,C.c_double
for name,ret,args in (
    ('ck_draw',U,[U,U,C.c_void_p,L]),('ck_event',I,[U,U,I]),
    ('bf_match',U,[S,L]*6+[D,D]),('bf_body',U,[S,L,C.c_void_p,L]),
    ('bf_offset',U,[S,L,S,L]),('ck_package',U,[S,L]),('ck_kind',U,[S,L]),('ck_name',U,[S,L])):
    fn=getattr(lib,name)
    fn.argtypes=args
    fn.restype=ret

@dataclass(frozen=True)
class Widget:
    kind:str
    id:int
    icon:str
    title:str
    hint:str

def draw(app,page):
    buf=C.create_string_buffer(32768)
    size=lib.ck_draw(app,page,buf,len(buf))
    if not size: raise ValueError('CoveKit could not draw this window.')
    return [Widget(k,int(i),icon,label,hint) for k,i,icon,label,hint in
            (row.split('\t') for row in buf.raw[:size].decode().splitlines())]

def text_call(fn,s):
    b=s.encode()
    return fn(b,len(b))

def fold(s):
    if s.isascii(): return s.casefold()
    return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if not unicodedata.combining(c))

def read_settings():
    args=DEFAULT.copy()
    try:
        data=json.loads(PREFS.read_text())
        for key in args:
            v=data.get(str(key))
            if type(v) is int and 0<=v<=100 and lib.ck_event(2,key,v)>=0:
                args[key]=v
    except (ValueError,AttributeError,OSError): pass
    return args

def atomic(path,text):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)

def save_setting(key,value):
    if key not in DEFAULT or type(value) is not int or not 0<=value<=100 or lib.ck_event(2,key,value)<0:
        raise ValueError('Unknown setting or unsupported value.')
    CONFIG.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (CONFIG/'prefs.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=read_settings()
        current[key]=value
        atomic(PREFS,json.dumps(current))
        return current
