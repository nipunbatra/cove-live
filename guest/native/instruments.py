"""Local clock, SQLite and /proc access for the Blood apps."""
import datetime
import sqlite3
import sys
from core import CONFIG, HERE
from services import Service
from session import row

class Calendar(Service):
    interval=12
    def __init__(self,folder=CONFIG):
        super().__init__(14,'Calendar',876,532)
        folder.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.db=sqlite3.connect(folder/'calendar.db',timeout=1)
        self.db.execute('CREATE TABLE IF NOT EXISTS event(id INTEGER PRIMARY KEY AUTOINCREMENT, day INTEGER, title TEXT)')
        self.db.execute('CREATE INDEX IF NOT EXISTS by_day ON event(day)')
        self.day=self.today()
    @staticmethod
    def today():
        return int(datetime.date.today().strftime('%Y%m%d'))
    def shutdown(self): self.db.close()
    def action(self,cmd,num,text):
        self.status=''
        try:
            with self.db:
                if cmd==1:
                    if not 10000101<=num<=99991231: raise ValueError('Invalid year.')
                    datetime.date(num//10000,num//100%100,num%100)
                    self.day=num
                elif cmd==2:
                    text=text.strip()
                    if not text or len(text)>100 or any(ord(c)<32 for c in text):
                        raise ValueError('Use 1–100 characters on one line.')
                    if num:
                        if not self.db.execute('UPDATE event SET title=? WHERE id=? AND day=?',(text,num,self.day)).rowcount:
                            raise ValueError('This event no longer exists.')
                    else:
                        count,=self.db.execute('SELECT count(*) FROM event WHERE day=?',(self.day,)).fetchone()
                        if count>=120: raise ValueError('This day has 120 events.')
                        self.db.execute('INSERT INTO event(day,title) VALUES (?,?)',(self.day,text))
                elif cmd==3:
                    self.db.execute('DELETE FROM event WHERE day=? AND id=?',(self.day,num))
        except ValueError as exc: self.status=str(exc)
        except sqlite3.Error: self.status='Could not save. Try again.'
    def body(self):
        start=self.day//100*100
        self.card=row('options4',self.today(),value=self.day)
        dots=[row('dot',day,value=count) for day,count in self.db.execute(
            'SELECT day,count(*) FROM event WHERE day BETWEEN ? AND ? GROUP BY day',(start+1,start+31))]
        return dots+[row('event',key,title=title) for key,title in self.db.execute(
            'SELECT id,title FROM event WHERE day=? ORDER BY title COLLATE NOCASE,id LIMIT 120',(self.day,))]

class Monitor(Service):
    interval=1
    def __init__(self,reader=None):
        super().__init__(16,'Activity Monitor',818,544)
        if reader is None:
            sys.path.insert(0,str(HERE.parent))
            from activity import sample
            reader=sample
        self.reader=reader
        self.last=None
    def body(self):
        snap=self.reader()
        before=self.last or snap
        self.last=snap
        ticks=max(1,snap['ticks']-before['ticks'])
        prev={(r['pid'],r['birth']):r['ticks'] for r in before['rows']}
        mem=snap['mem']
        total=mem['MemTotal']//1048576
        used=total-mem['MemAvailable']//1048576
        self.card=row('options4',snap['busy']-before['busy'],ticks,str(used),str(total),snap['cores'],str(len(snap['rows'])))
        return [row('proc',r['pid'],r['threads'],r['label'],value=r['rss']//1024,
                    extra=str(max(0,r['ticks']-prev.get((r['pid'],r['birth']),r['ticks']))))
                for r in snap['rows']]
