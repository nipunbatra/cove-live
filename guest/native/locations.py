"""Local session records never restore a Mac mount, Trash, hidden folder or symlink."""
import json
from pathlib import Path
from core import HOME, CONFIG, atomic, read_settings

TABS=CONFIG/'tabs.json'
SAVED=CONFIG/'searches.json'

def relative(path):
    if not path.is_relative_to(HOME) or not path.is_dir() or path.resolve()!=path: return
    rel=path.relative_to(HOME)
    if any(p.startswith('.') or not p.isprintable() for p in rel.parts): return
    return str(rel)

def decode(raw):
    if type(raw) is not str or len(raw)>4096 or Path(raw).is_absolute(): return
    path=HOME/raw
    try:
        if relative(path)==raw: return path
    except (ValueError,OSError,RuntimeError): pass

def records(file,count):
    try:
        if file.stat().st_size>65536: return []
        data=json.loads(file.read_text())
        if isinstance(data,list): return [v for v in data[:count] if isinstance(v,dict)]
    except (OSError,ValueError,RecursionError): pass
    return []

def store_tabs(window):
    if not window.remember or not read_settings()[54]: return
    window.tabs[window.tab]=window.snapshot()
    rows=[]
    for i,t in enumerate(window.tabs):
        path=relative(t['path'])
        if path is None: continue
        rows.append(dict(path=path,active=i==window.tab,grid=t['grid'],sort=t['sort'],reverse=t['reverse']))
    atomic(TABS,json.dumps(rows))

def restore(window):
    if not window.remember or not window.prefs[54]: return
    tabs=[]
    active=0
    for item in records(TABS,6):
        path=decode(item.get('path'))
        if not path: continue
        state=window.snapshot()
        state.update(path=path,hidden=False,grid=item.get('grid') is True,reverse=item.get('reverse') is True)
        sort=item.get('sort')
        if type(sort) is int and 0<=sort<=3: state['sort']=sort
        if item.get('active') is True: active=len(tabs)
        tabs.append(state)
    if tabs:
        window.tabs=tabs
        # switch() saves the outgoing state, so install the desired state after the initial snapshot.
        window.tabs.insert(0,window.snapshot())
        window.switch(active+1)
        window.tabs.pop(0)
        window.tab-=1

def searches():
    result=[]
    for item in records(SAVED,5):
        path=decode(item.get('path'))
        q=item.get('query')
        if path and type(q) is str and q.strip() and q.isprintable() and len(q)<=180:
            result.append((path,q))
    return result

def toggle(path,q):
    if relative(path) is None or not q.strip() or len(q)>180 or not q.isprintable():
        raise ValueError('Search in a visible guest folder first.')
    rows=searches()
    if (path,q) in rows: rows.remove((path,q))
    elif len(rows)==5: raise ValueError('Remove a saved search first. You can keep up to five.')
    else: rows.insert(0,(path,q))
    atomic(SAVED,json.dumps([dict(path=relative(p),query=query) for p,query in rows]))
