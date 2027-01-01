"""Offline integration checks on ARM64 Debian with /opt/cove installed."""
import os,sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
home=tempfile.TemporaryDirectory()
os.environ['HOME']=home.name
sys.path[:0]=['/opt/cove/native','/opt/cove']
import instruments as ins, panels, services, artwork, core

def events(packet):
    return [line.split('\t') for line in packet.decode().splitlines() if line.startswith('event\t')]

class Agenda(unittest.TestCase):
    def setUp(self):
        self.folder=Path(home.name)/self._testMethodName
        self.calendar=ins.Calendar(self.folder)
        self.addCleanup(self.calendar.shutdown)
        self.send=self.calendar.respond
        self.send(1,20280229,'')
    def test_leap(self):
        self.assertEqual(self.calendar.day,20280229)
    def test_invalid(self):
        self.send(1,20270229,'')
        self.assertEqual(self.calendar.day,20280229)
        self.assertTrue(self.calendar.status)
    def test_reopen(self):
        self.send(2,0,'13:00 Café')
        other=ins.Calendar(self.folder)
        self.addCleanup(other.shutdown)
        self.assertEqual(events(other.respond(1,20280229,''))[0][3],'13:00 Café')
    def test_order(self):
        for label in ['15:00 Lab','08:00 Train']: packet=self.send(2,0,label)
        self.assertEqual(events(packet)[0][3],'08:00 Train')
    def test_empty(self):
        self.assertFalse(events(self.send(2,0,'   ')))
    def test_bound(self):
        for data in ('x'*101,'a\tb','x\nz','\0name'):
            self.assertFalse(events(self.send(2,0,data)))
    def test_update(self):
        self.send(2,0,'First')
        packet=self.send(2,1,'Revised')
        self.assertEqual([r[3] for r in events(packet)],['Revised'])
    def test_stale(self):
        self.send(2,999,'Update')
        self.assertIn('no longer',self.calendar.status)
    def test_deletion(self):
        self.send(2,0,'Coffee')
        self.send(2,0,'Tea')
        self.assertEqual([r[3] for r in events(self.send(3,1,''))],['Tea'])
    def test_other_day(self):
        self.send(2,0,'Coffee')
        self.assertFalse(events(self.send(1,20280228,'')))
        self.send(3,1,'')
        self.assertEqual(len(events(self.send(1,20280229,''))),1)
    def test_marks(self):
        self.send(2,0,'Coffee')
        self.assertIn(b'dot\t20280229',self.send(1,20280201,''))
        self.assertNotIn(b'dot\t20280229',self.send(1,20280301,''))
    def test_max_packet(self):
        for _ in range(120): packet=self.send(2,0,'🌲'*100)
        self.assertLess(len(packet),65536)
        self.assertEqual(len(events(packet)),120)
        self.send(2,0,'More')
        self.assertIn('120',self.calendar.status)
    def test_unchanged(self):
        self.assertEqual(self.send(90,0,''),b'=')

def snap(clock=100,birth='23'):
    return dict(mem={'MemTotal':4096<<20,'MemAvailable':1536<<20},ticks=clock,busy=clock//2,cores=4,
        rows=[dict(pid=7,label='Editor',rss=20<<20,threads=3,ticks=clock//4,birth=birth)])

class Readings(unittest.TestCase):
    def pair(self,birth):
        m=ins.Monitor(iter([snap(),snap(200,birth)]).__next__)
        m.body()
        return m,m.body()[0].split('\t')
    def test_delta(self):
        m,r=self.pair('23')
        self.assertEqual(r[6],'25')
        self.assertTrue(m.card.startswith('options4\t50\t100\t2560\t4096\t4\t1'))
    def test_pid_reuse(self):
        m,r=self.pair('24')
        self.assertEqual(r[6],'0')
    def test_units(self):
        m,r=self.pair('23')
        self.assertEqual(r[5],'20480')
    def test_real_sample(self):
        data=ins.Monitor().respond(0,0,'')
        self.assertIn(f'proc\t{os.getpid()}\t'.encode(),data)
    def test_throttle(self):
        m=ins.Monitor(snap)
        m.respond(0,0,'')
        self.assertEqual(m.respond(90,0,''),b'=')
    def test_calculator_seed(self):
        service=services.start('calc',['1+2'])
        self.assertEqual((service.app,service.query),(15,'1+2'))
    def test_apps(self):
        for app,n in [('calendar',14),('calc',15),('monitor',16)]:
            svc=services.start(app,[])
            self.assertEqual(svc.app,n)
            if hasattr(svc,'shutdown'): svc.shutdown()
            self.assertIn('cove-'+app,panels.DEFAULT)
            self.assertTrue(panels.matches('cove-'+app,'Cove-'+app))
    def test_dock_slots(self):
        slots=[panels.dock_slot(i) for i in range(15)]
        self.assertEqual(len(set(slots)),15)
        for k in slots:
            self.assertTrue(30<=k<64)
            self.assertEqual(len(artwork.icon('trash.svg',k)),64*64*4)
    def test_widget_date(self):
        panel=object.__new__(panels.Panel)
        panel.name='widget'
        with patch('panels.spawn') as call:
            panel.action(100,20280229,'')
            call.assert_called_once_with('cove-calendar','20280229')
        svc=services.start('calendar',['20280229'])
        self.addCleanup(svc.shutdown)
        self.assertEqual(svc.day,20280229)
    def test_assets(self):
        for icon in ['calendar','monitor','calc','controls']:
            self.assertEqual(len(artwork.icon(icon+'.svg',16)),64*64*4)
    def test_clock(self):
        panel=object.__new__(panels.Panel)
        panel.name='bar'
        with patch('panels.spawn') as call:
            panel.action(100,9,'')
            call.assert_called_once_with('cove-calendar')
    def test_controls(self):
        panel=object.__new__(panels.Panel)
        panel.name='bar'
        with patch('panels.spawn') as call:
            panel.action(100,10,'')
            call.assert_called_once_with('cove-controls')
    def test_launcher_uses_argument(self):
        panel=object.__new__(panels.Panel)
        panel.name='launcher'
        panel.query='23 * 5'
        with patch('panels.spawn') as call:
            panel.action(102,0,'')
            call.assert_called_once_with('cove-calc',panel.query)
        self.assertTrue(panel.closed)

if __name__=='__main__': unittest.main()
