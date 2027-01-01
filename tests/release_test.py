"""Exercise the native search, settings and frame adapters in an isolated guest home."""
import os, sys, tempfile, threading, time, unittest
from pathlib import Path
from types import SimpleNamespace as Record
from unittest.mock import Mock, patch

home = tempfile.TemporaryDirectory()
os.environ['HOME'] = home.name
sys.path[:0] = ['/opt/cove/native', '/opt/cove']
import core, files, discovery, frame


class Providers(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=home.name)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stop = threading.Event()
        self.sent = []

    def put(self, name, text='SólAr'):
        p = self.root/name
        p.parent.mkdir(exist_ok=True)
        p.write_text(text)
        return p

    def results(self, q='text:solar'):
        return discovery.file_results(q,self.stop,self.root,self.sent.append)

    def test_ascii(self):
        self.assertEqual(core.fold('Test.XY-41'),'test.xy-41')

    def test_unicode(self):
        self.assertEqual(core.fold('CAFÉ Straße'),'cafe strasse')

    def test_nested(self):
        self.put('notes/march.md')
        hits, limited = self.results()
        self.assertEqual(hits, self.sent)
        self.assertEqual(hits[0].detail, '~/notes')
        self.assertFalse(limited)

    def test_hidden(self):
        self.put('.hidden')
        self.put('.secrets/paper')
        self.assertEqual(self.results(), ([],False))
        self.assertFalse(self.sent)

    def test_symlink(self):
        (self.root/'alias.txt').symlink_to(self.put('.private'))
        self.assertEqual(self.results(), ([],False))

    def test_binary(self):
        self.put('test.txt','solar\0panel')
        self.assertEqual(self.results(), ([],False))

    def test_oversize(self):
        self.put('notes.txt','solar'+' '*262144)
        self.assertEqual(self.results(), ([],False))

    def test_at_bound(self):
        self.put('notes.txt','solar'+' '*(262144-5))
        self.assertEqual(len(self.results()[0]),1)

    def test_multiple(self):
        self.put('a.txt','solar power')
        self.put('b.txt','solar wind')
        self.results('text:solar text:wind')
        self.assertEqual([h.title for h in self.sent],['b.txt'])

    def test_name_sorted(self):
        self.put('b.py')
        self.put('a.py')
        hits,_ = self.results('ext:py')
        self.assertFalse(self.sent)
        self.assertEqual([h.title for h in hits],['a.py','b.py'])

    def test_badges(self):
        for name in ('input.py','table.csv','photo.png','report.pdf','log.txt'):
            self.put(name)
        hits,_ = self.results()
        self.assertEqual({h.icon for h in hits},{8,9,10,11,14})

    def test_bound(self):
        for i in range(48): self.put(f'{i}.txt')
        hits,limited = self.results()
        self.assertTrue(limited)
        self.assertEqual((len(self.sent),len(hits)),(40,40))

    def test_stop(self):
        self.put('file')
        self.stop.set()
        self.assertEqual(self.results(),([],False))
        self.assertFalse(self.sent)

    def test_interrupt(self):
        for i in range(4): self.put(f'{i}.py')
        def emit(hit):
            self.sent.append(hit)
            self.stop.set()
        hits,_=discovery.file_results('text:solar',self.stop,self.root,emit)
        self.assertEqual(len(self.sent),1)
        self.assertFalse(hits)

    def test_swapped(self):
        p = self.put('demo.txt')
        self.results()
        self.put('.other').replace(p)
        with self.assertRaises(ValueError): discovery.open_match(self.sent[0],True)

    @patch('discovery.spawn')
    def test_reveal(self,spawn):
        p = self.put('example/src.py')
        self.results()
        discovery.open_match(self.sent[0],True)
        spawn.assert_called_once_with('cove-files','--folder',str(p.parent))

    @patch('discovery.open_file')
    def test_open(self,opener):
        p = self.put('code.py')
        self.results()
        discovery.open_match(self.sent[0])
        opener.assert_called_once_with(p,'code')


class Streaming(unittest.TestCase):
    def setUp(self):
        self.search=discovery.Discovery()
        self.go=threading.Event()
        self.ready=threading.Event()
        self.done=threading.Event()
        self.addCleanup(self.search.cancel)
        self.addCleanup(self.go.set)
        self.hits=[discovery.Match('File',str(i),'Home',8,i) for i in range(50)]

    def start(self,provider=None):
        def scan(query,stop,root,emit):
            emit(self.hits[1])
            self.ready.set()
            self.go.wait(3)
            emit(self.hits[0])
            self.done.set()
            return self.hits[:2],False
        with patch('discovery.file_results',provider or scan):
            self.search.begin('file:text:demo',{}, {},[])
            self.assertTrue(self.ready.wait(3))

    def finish(self):
        self.go.set()
        end=time.monotonic()+3
        while self.search.snapshot()[1] and time.monotonic()<end: time.sleep(.01)
        hits,pending,limited=self.search.snapshot()
        self.assertFalse(pending)
        return hits,limited

    def test_pending(self):
        self.start()
        self.assertEqual(self.search.snapshot(),([self.hits[1]],True,False))
        self.finish()

    def test_stable_order(self):
        self.start()
        self.assertEqual(self.finish(),(self.hits[1::-1],False))

    def test_snapshot_is_copy(self):
        self.start()
        self.search.snapshot()[0].clear()
        self.assertEqual(len(self.finish()[0]),2)

    def test_cancel(self):
        self.start()
        self.search.cancel()
        self.go.set()
        self.assertTrue(self.done.wait(3))
        self.assertEqual(self.search.snapshot(),([],False,False))

    def test_replace(self):
        self.start()
        self.search.begin('app:editor',{'editor':('Editor','')},{'editor':31},[])
        self.go.set()
        self.assertTrue(self.done.wait(3))
        self.assertEqual([h.target for h in self.finish()[0]],['editor'])

    def test_repeated_query(self):
        self.start()
        previous=self.search.stop
        self.search.begin('file:text:demo',{}, {},[])
        self.assertIs(self.search.stop,previous)
        self.finish()

    def test_emit_limit(self):
        def scan(q,stop,root,emit):
            for h in self.hits: emit(h)
            self.ready.set()
            return list(reversed(self.hits)),True
        self.start(scan)
        self.assertEqual(self.finish(),(self.hits[:40],True))

    def test_provider_error(self):
        def scan(*args):
            self.ready.set()
            raise PermissionError()
        self.start(scan)
        self.assertEqual(self.finish(),([],True))


class Desktop(unittest.TestCase):
    def setUp(self):
        core.PREFS.unlink(missing_ok=True)

    def test_defaults(self):
        self.assertEqual(core.read_settings()[32],4)

    def test_pictures(self):
        for choice in range(5):
            core.save_setting(32,choice)
            self.assertEqual(core.read_settings()[32],choice)

    def test_bad_picture(self):
        with self.assertRaises(ValueError): core.save_setting(32,5)

    def test_bool(self):
        with self.assertRaises(ValueError): core.save_setting(32,True)

    def test_legacy(self):
        core.save_setting(32,3)
        core.save_setting(31,5)
        self.assertEqual(core.read_settings()[32],3)

    def test_restore(self):
        self.assertEqual(frame.recovered((-2,0,1500,955),1440,900),(0,33,1440,777))

    def test_inside(self):
        rect=(90,120,800,530)
        self.assertEqual(frame.recovered(rect,1440,900),rect)

    def test_new_frames(self):
        for app in ('editor','calendar','calc','preview','monitor','terminal','notifications','overview','files','settings','launcher','software','gallery','other'):
            with self.subTest(app=app):
                win=Mock()
                win.get_wm_class.return_value=('','Cove-'+app)
                win.get_full_property.return_value=None
                win.get_geometry.return_value=Record(width=820,height=580)
                conn,root=Mock(),Mock()
                root.get_full_property.return_value=Record(value=[12])
                root.translate_coords.return_value=Record(x=1400,y=970)
                conn.create_resource_object.return_value=win
                frame.recover(conn,root,1440,900)
                if app in ('gallery','other'): win.configure.assert_not_called()
                else: win.configure.assert_called_once_with(x=620,y=230,width=820,height=580)
                conn.flush.assert_called_once()


if __name__=='__main__': unittest.main()
