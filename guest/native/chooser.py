"""Cove Files service for Tantu pickers. Paths never come from UI row labels."""
import os
import stat
from core import HOME, PROJECTS, BIN, fold
from session import row

def checked(path, previous, folder):
    from files import allowed
    if not allowed(path):
        raise ValueError('This location is unavailable.')
    current = path.lstat()
    if not os.path.samestat(current, previous):
        raise ValueError('An item changed. Refresh and select it again.')
    if not (stat.S_ISDIR if folder else stat.S_ISREG)(current.st_mode):
        raise ValueError('Select regular files to copy.' if not folder else 'Choose a folder.')
    return path

def selection(service, text):
    if service.page == 7 or service.busy:
        raise ValueError('Wait for the folder to finish loading.')
    ids = text.split(',')
    if not 1 <= len(ids) <= 50 or not all(s.isdecimal() and len(s) <= 5 for s in ids):
        raise ValueError('Choose files on this page.')
    values = [int(i) for i in ids]
    if len(set(values)) != len(values):
        raise ValueError('Duplicate file selection.')
    result = []
    for n in values:
        if n < 1 or n > len(service.entries) or (n-1)//50 != service.number-1:
            raise ValueError('Select files on the current page.')
        p, _, info, *_ = service.entries[n-1]
        result.append((checked(p, info, False), info))
    return result

def copy_batch(service, entries, folder, original):
    from files import copy_regular
    checked(folder, original, True)
    if not folder.is_relative_to(HOME) or folder.is_relative_to(BIN):
        raise ValueError('Choose a writable folder in Home.')
    names = set()
    for p, info in entries:
        checked(p, info, False)
        if p.stat().st_size > 128*1024*1024:
            raise ValueError('Use Linux Files for copies over 128 MB.')
        if p.name in names or os.path.lexists(folder/p.name):
            raise ValueError(f'“{p.name}” already exists. Choose another folder.')
        names.add(p.name)
    # All conflicts are checked before creating anything. Never replace a file.
    done = 0
    try:
        for p, info in entries:
            checked(folder, original, True)
            copy_regular(checked(p, info, False), folder/p.name)
            done += 1
    except (OSError, ValueError) as exc:
        service.refresh()
        raise ValueError(f'Copied {done} of {len(entries)} files. {exc}') from exc
    service.notice = f'Copied {done} item' + ('s' if done != 1 else '') + ' to ' + folder.name
    service.refresh()

class Chooser:
    def __init__(self, service, entries=None, target=0):
        self.service = service
        self.sources = entries
        folder = service.path if service.page < 6 else PROJECTS
        if target:
            if not entries or service.page >= 6 or not 0 < target <= len(service.entries) or (target-1)//50 != service.number-1:
                raise ValueError('Unavailable destination.')
            p, _, info, *_ = service.entries[target-1]
            folder = checked(p, info, True)
        self.show(folder)

    def show(self, folder, page=0):
        from files import allowed, scan
        import threading
        if not folder.is_relative_to(HOME) or not allowed(folder) or not folder.is_dir():
            raise ValueError('Choose a local folder.')
        original = folder.lstat()
        rows, limited = scan(folder, '', self.service.hidden, threading.Event())
        rows = sorted((r for r in rows if not self.sources or r[3]=='folder'),
                      key=lambda r:(r[3]!='folder', fold(r[1])))
        self.options = []
        def choose(label, hint, fn, icon=20):
            self.options.append((label, hint, fn, icon))
        if folder != HOME:
            choose('Enclosing folder', 'Up', lambda: self.show(folder.parent))
            for place in (PROJECTS,HOME/'Downloads',HOME/'Documents',HOME/'Pictures'):
                if place not in (folder,folder.parent) and place.is_dir() and allowed(place):
                    choose(place.name, 'Favorite', lambda dest=place: self.show(dest))
        if page:
            choose('Previous page', '‹', lambda: self.show(folder, page-1))
        for p,name,info,kind,badge,_ in rows[page*32:page*32+32]:
            if kind=='folder':
                choose(name, 'Folder  ›', lambda p=p,info=info: self.show(checked(p,info,True)))
            else:
                choose(name, 'Open', lambda p=p,info=info,k=kind: self.service.open(checked(p,info,False), k),badge)
        if (page+1)*32<len(rows):
            choose('Next page', '›', lambda: self.show(folder, page+1))
        caption = 'Home' if folder == HOME else '~/' + str(folder.relative_to(HOME))
        if limited: caption += '   ·   Result limit reached'
        if self.sources:
            count = len(self.sources)
            self.service.sheet(f'Copy {count} file' + ('s' if count!=1 else ''), caption,
                               action='Copy Here', confirm=lambda _:copy_batch(self.service,self.sources,folder,original))
        else:
            self.service.sheet('Open a file',caption)
        self.service.dialog.extend(row('choice',i,icon,title=label,hint=hint)
                                   for i,(label,hint,_,icon) in enumerate(self.options))
        if not self.options:
            self.service.dialog.append(row('note',title='This folder is empty.'))

    def pick(self, index):
        if not 0 <= index < len(self.options):
            raise ValueError('Choose a listed item.')
        self.options[index][2]()
