"""Freedesktop notification service and the user's local notification history."""
import sqlite3,os,time,html,re,subprocess
from core import CONFIG

BUS='org.freedesktop.Notifications'
def clean(value):
    return html.unescape(re.sub('<[^>]{1,100}>','',str(value)))[:210]

class History:
    def __init__(self):
        CONFIG.mkdir(mode=0o700,parents=True,exist_ok=True)
        self.conn=sqlite3.connect(CONFIG/'alerts.db',isolation_level=None)
        self.conn.executescript('''
            CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT,
                app TEXT,title TEXT,body TEXT,stamp REAL,until REAL);
            CREATE TABLE IF NOT EXISTS prefs(key TEXT PRIMARY KEY,enabled INTEGER);
        ''')
    def quiet(self):
        return bool((self.conn.execute("SELECT enabled FROM prefs WHERE key='quiet'").fetchone() or (0,))[0])
    def toggle(self):
        self.conn.execute("INSERT OR REPLACE INTO prefs VALUES('quiet',?)",(int(not self.quiet()),))
        if self.quiet(): self.conn.execute('UPDATE alerts SET until=0')
    def add(self,app,title,body,replace=0,timeout=-1):
        now=time.time()
        until=now+(5 if timeout<=0 else min(30,timeout/1000))
        args=clean(app),clean(title),clean(body),now,0 if self.quiet() else until
        if replace and self.conn.execute('UPDATE alerts SET app=?,title=?,body=?,stamp=?,until=? WHERE id=?',
                (*args,int(replace))).rowcount: return int(replace)
        ident=self.conn.execute('INSERT INTO alerts VALUES(NULL,?,?,?,?,?)',args).lastrowid
        self.conn.execute('DELETE FROM alerts WHERE id NOT IN (SELECT id FROM alerts ORDER BY stamp DESC LIMIT 40)')
        return ident
    def items(self):
        return self.conn.execute('SELECT * FROM alerts ORDER BY stamp DESC').fetchall()
    def clear(self,num=0):
        if num: self.conn.execute('DELETE FROM alerts WHERE id=?',(num,))
        else: self.conn.execute('DELETE FROM alerts')

def serve():
    import dbus,dbus.service
    from dbus.mainloop.glib import DBusGMainLoop
    from gi.repository import GLib
    DBusGMainLoop(set_as_default=True)
    class Daemon(dbus.service.Object):
        banner=None
        @dbus.service.method(BUS,in_signature='',out_signature='as')
        def GetCapabilities(self): return ['body']
        @dbus.service.method(BUS,in_signature='',out_signature='ssss')
        def GetServerInformation(self): return ('Cove Notifications','Cove','0.17','1.2')
        @dbus.service.method(BUS,in_signature='susssasa{sv}i',out_signature='u')
        def Notify(self,app,replace,icon,title,body,actions,hints,ms):
            num=store.add(app,title,body,replace,ms)
            if not store.quiet():
                if self.banner is None or self.banner.poll() is not None:
                    self.banner=subprocess.Popen(['cove-toast'])
            return num
        @dbus.service.method(BUS,in_signature='u',out_signature='')
        def CloseNotification(self,num):
            store.clear(int(num))
            self.NotificationClosed(num,3)
        @dbus.service.signal(BUS,signature='uu')
        def NotificationClosed(self,num,reason): pass
    store=History()
    name=dbus.service.BusName(BUS,bus=dbus.SessionBus(),do_not_queue=True)
    service=Daemon(name,'/org/freedesktop/Notifications')
    if not store.items():
        store.add('Cove','Welcome to Cove Live','Press F9 to search or F8 to see all four desks.',timeout=1)
    GLib.MainLoop().run()

if __name__=='__main__': serve()
