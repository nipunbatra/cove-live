"""Linux bindings for declarative settings controls."""
from core import HOME,save_setting,lib,fold
from session import Session,spawn,size,row
import os,re,platform,shutil,subprocess
from pathlib import Path

def sound(command,*args):
    return subprocess.check_output(['pactl',command,'@DEFAULT_SINK@',*args],text=True,stderr=subprocess.STDOUT,
                                   timeout=2,env=dict(os.environ,LC_ALL='C'))

def audio():
    return {42:min(100,int(re.search(r'(\d+)%',sound('get-sink-volume')).group(1))),
            43:int('yes' in sound('get-sink-mute'))}

class Settings(Session):
    def __init__(self):
        super().__init__(2,1)
        self.icons[23]='estuary.svg'
        self.status='Ctrl+1 to Ctrl+6 switches sections. Changes save automatically.'
    def action(self,cmd,num):
        if lib.ck_event(2,cmd,num)<0: raise ValueError('Invalid setting.')
        if 1<=cmd<=6: self.page=cmd
        elif cmd in self.prefs:
            self.prefs=save_setting(cmd,num)
            if cmd==54 and not num:
                from core import CONFIG
                (CONFIG/'tabs.json').unlink(missing_ok=True)
            if cmd==55 and not num:
                from path_index import clear
                clear()
            if cmd==30:
                subprocess.run(['python3','-B','/opt/cove/windowing.py'],check=True,timeout=3)
                spawn('openbox','--reconfigure')
        elif cmd==42: sound('set-sink-volume',str(num)+'%')
        elif cmd==43: sound('set-sink-mute',str(num))
        elif cmd==44: spawn('pavucontrol')
        elif cmd in (46,47): spawn('cove-files','1' if cmd==46 else '7')
        elif cmd==50: spawn('cove-software')
    def body(self):
        if self.query:
            results=[]
            for n in self.nodes:
                if n.kind!='nav': continue
                from core import draw
                text=' '.join([n.title]+[x.title+' '+x.hint for x in draw(2,n.id) if x.kind not in ('nav','sidebar','window')])
                if fold(self.query) in fold(text): results.append(row('link',n.id,title=n.title))
            return results or [row('note',title='No matching settings.')]
        state=self.prefs.copy()
        if self.page==4:
            try: state.update(audio())
            except (OSError,subprocess.SubprocessError,AttributeError):
                return [row('note',title='No audio output is available.'),row('link',44,title='Volume Control')]
        out=[]
        for n in self.nodes:
            if n.kind in ('nav','sidebar','window'): continue
            if n.kind=='disk':
                total,_,free=shutil.disk_usage(HOME)
                out.append(row('disk',title=f'{size(free)} available',hint=f'{size(total-free)} of {size(total)} in use',value=round((total-free)*100/total)))
            elif n.kind=='system':
                memory=int(Path('/proc/meminfo').read_text().split()[1])*1024
                disk='Persistent' if 'upperdir=/run/live/persistence/' in Path('/proc/mounts').read_text() else 'Temporary'
                for label,data in [('Operating system',platform.freedesktop_os_release()['PRETTY_NAME']),('Kernel',platform.release()),('Processor',f'{os.cpu_count()} virtual CPUs  ·  {platform.machine()}'),('Memory',size(memory)),('Session',disk)]:
                    out.append(row('detail',title=label,hint=data))
            else: out.append(row(n.kind,n.id,18 if n.kind=='about' else 0,n.title,n.hint,state.get(n.id,0)))
        return out
