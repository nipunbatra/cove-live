"""Debian and installed-application adapters for Cove Software."""
import os,sys,shutil,subprocess,threading
from pathlib import Path
from core import HERE,lib,fold,text_call
from session import Session,spawn,row,page_rows
sys.path.insert(0,str(HERE.parent))
import catalog

def valid(pkg):
    return bool(text_call(lib.ck_package,pkg)) and not pkg.endswith(('+','-'))

def index_ready():
    return any(Path('/var/lib/apt/lists').glob('*_Packages*'))

def apt_args(pkg):
    if not valid(pkg): raise ValueError('Choose a Debian package name.')
    return ['--no-remove','install','--',pkg]

def run(*args):
    result=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',
        env=dict(os.environ,LC_ALL='C'),stdin=subprocess.DEVNULL)
    if result.returncode: raise ValueError(result.stdout[-1300:] or 'Package manager unavailable.')
    return result.stdout

def logo(entry):
    g=entry.get_icon()
    if hasattr(g,'get_file'): return g.get_file().get_path()
    if not hasattr(g,'get_names'): return ''
    for name in g.get_names()[:2]:
        for root in ('/usr/share/icons/hicolor','/usr/share/icons/Adwaita'):
            for folder in ('scalable','64x64','48x48','32x32','128x128'):
                p=Path(root)/folder/'apps'/(name+('.svg' if folder=='scalable' else '.png'))
                if p.is_file(): return str(p)
        p=Path('/usr/share/pixmaps')/(name+'.png')
        if p.is_file(): return str(p)
    return ''

class Software(Session):
    def __init__(self):
        super().__init__(3,1)
        self.job=None
        self.pending={}
        self.names=None
        self.slots={}
        self.refresh()
    def refresh(self):
        self.names=None
        self.versions={}
        state=run('dpkg-query','-W','-f=${Package}\\t${db:Status-Status}\\t${Version}\\n')
        for line in state.splitlines():
            parts=line.split('\t')
            if len(parts)==3 and parts[1]=='installed': self.versions[parts[0]]=parts[2]
        self.apps={}
        for key,entry,file in catalog.entries():
            self.apps[key]=(catalog.LABELS.get(file.stem,entry.get_display_name()),entry,catalog.category(entry))
            if not self.slots and len(self.apps)<=34:
                self.icons[29+len(self.apps)]=logo(entry)
        if not self.slots: self.slots={key:i for i,key in enumerate(self.apps,30) if i<64}
        self.status=f'{len(self.apps)} desktop apps   ·   {len(self.versions):,} packages installed'
    def launch(self,key):
        if key in self.apps: self.apps[key][1].launch([],None)
    def start(self,kind,pkg=''):
        if self.busy: return
        if kind!='index': apt_args(pkg)
        if kind=='check' and not index_ready():
            self.sheet('Download the Debian index?', 'Software needs an up-to-date list of available packages.',
                     ['A network connection is required.', 'You can review '+pkg+' before installing it.'],
                     'Download',lambda _:self.start('index',pkg))
            return
        self.busy=True
        self.outcome=None
        self.status={'index':'Updating the Debian index…','check':f'Checking dependencies for {pkg}…','install':f'Installing {pkg}…'}[kind]
        def work():
            try:
                if kind=='index': output=run('sudo','-n','apt-get','-o','APT::Update::Error-Mode=any','update')
                elif kind=='check':
                    output=run('apt-get','-s',*apt_args(pkg))
                    if not any(line.startswith('Inst '+pkg+' ') for line in output.splitlines()):
                        raise ValueError('No matching installable package. Refresh the index or check Installed.')
                else: output=run('sudo','-n','apt-get','-y',*apt_args(pkg))
                self.outcome=(True,kind,pkg,output.splitlines())
            except (OSError,ValueError) as e: self.outcome=(False,kind,pkg,str(e).splitlines())
        self.job=threading.Thread(target=work)
        self.job.start()
    def finish(self):
        if not self.busy or self.outcome is None: return
        ok,kind,pkg,lines=self.outcome
        self.busy=False
        if not ok:
            self.status='Unable to complete the request.'
            self.sheet('Package manager',self.status,lines[-15:],'Refresh index' if kind=='check' else '',
                       lambda _:self.start('index'))
        elif kind=='check':
            packages=[s.split()[1] for s in lines if s.startswith('Inst ')]
            self.status='Review the installation before continuing.'
            unit='package' if len(packages)==1 else 'packages'
            self.sheet('Install '+pkg+'?',f'Debian will install or update {len(packages)} {unit} on this guest.',
                       packages,'Install',lambda _:self.start('install',pkg))
        else:
            self.refresh()
            self.status='Debian index updated.' if kind=='index' else pkg+' installed.'
            if kind=='index' and pkg:
                if index_ready(): self.start('check',pkg)
                else: self.sheet('Debian index unavailable','Check the connection, then refresh the index.')
    def action(self,cmd,num):
        if cmd==90: self.finish()
        elif 1<=cmd<=6: self.page=cmd
        elif self.busy: return
        elif cmd==60: self.refresh()
        elif cmd==61:
            self.sheet('Refresh Debian index?','Download the current package lists from Debian.',(),
                       'Refresh',lambda _:self.start('index'))
        elif cmd==62:
            if 'code.desktop' in self.apps: self.launch('code.desktop')
            else: spawn('cove-terminal','-e','cove-vscode')
        elif cmd==100 and num in self.pending:
            action,target=self.pending[num]
            if action==3: self.launch(target)
            elif action==2: self.sheet(target,'Installed version '+self.versions[target])
            elif action==1: self.start('check',target)
    def body(self):
        out=[]
        self.pending={}
        q=fold(self.query.strip())
        def card(pkg,name,detail,key=''):
            i=len(self.pending)+1
            state=int(pkg in self.versions or bool(key))+2*bool(key)+4*self.busy
            action=lib.ck_event(3,63,state)
            self.pending[i]=(action,key or pkg)
            out.append(row('app',i,self.slots.get(key,0),name,detail,0,('','Get','Installed','Open')[action],name[:1].upper()))
        if self.page==2:
            for key,(name,app,section) in sorted(self.apps.items(),key=lambda a:a[1][0].lower()):
                if q in fold(name+' '+key): card('',name,section,key)
        elif self.page==6:
            if self.names is None: self.names=sorted(set(run('apt-cache','pkgnames').splitlines()))
            out.append(row('note',title='Search Debian by package name. Use Refresh index for the latest packages.'))
            if q:
                matches=[pkg for pkg in self.names if q in pkg and valid(pkg)]
                matches.sort(key=lambda x:(x!=q,not x.startswith(q),x))
                for pkg in matches[:200]: card(pkg,pkg,self.versions.get(pkg,'Debian package'),pkg+'.desktop' if pkg+'.desktop' in self.apps else '')
                if not matches: out.append(row('note',title='No results. Refresh the index and try again.'))
        else:
            for n in self.nodes:
                if n.kind=='feature' and not q:
                    out.append(row('feature',62,self.slots.get('code.desktop',0),n.title,n.hint,
                              extra='Open' if 'code.desktop' in self.apps else 'Review…',tail='V'))
                if n.kind!='package' or self.page not in (1,n.id) or q not in fold(n.title+' '+n.icon+' '+n.hint): continue
                key=n.icon+'.desktop'
                card(n.icon,n.title,n.hint,key if key in self.apps else '')
        return page_rows(out,self.number,28) or [row('note',title='No matching apps.')]
