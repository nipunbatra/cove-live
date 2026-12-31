"""Run on ARM64 Debian with /opt/cove installed. No session bus or display required."""
import os,sys,time,tempfile,json,unittest
from pathlib import Path
from unittest.mock import patch
sandbox=tempfile.TemporaryDirectory()
os.environ['HOME']=sandbox.name
sys.path[:0]=['/opt/cove/native','/opt/cove']
import services as sv, panels, alerts, core
from PIL import Image
core.PROJECTS.mkdir()
P=core.PROJECTS

class Editor(unittest.TestCase):
    def setUp(self):
        self.p=P/'main.py'
        self.p.write_text("print('hello')\n")
        self.e=sv.Editor([self.p])
    def test_utf8(self):
        self.e.respond(210,0,'main.py\nαβγ\n\tλ')
        self.assertEqual(self.p.read_text(),'αβγ\n\tλ')
    def test_conflict(self):
        self.p.write_text('outside')
        result=self.e.respond(210,0,'main.py\nstale')
        self.assertIn(b'changed',result)
        self.assertEqual(self.p.read_text(),'outside')
    def test_fresh(self):
        e=sv.Editor([])
        e.respond(210,0,'new.md\n# Title')
        self.assertEqual((P/'new.md').read_text(),'# Title')
    def test_no_overwrite(self):
        with self.assertRaises(ValueError): sv.Editor([]).save('main.py','')
    def test_copy(self):
        self.e.save('copy.py','copy')
        self.assertEqual(self.p.read_text(),"print('hello')\n")
        self.assertEqual((P/'copy.py').read_text(),'copy')
    def test_chmod(self):
        self.p.chmod(0o750)
        self.e.save('main.py','main')
        self.assertEqual(self.p.stat().st_mode&0o777,0o750)
    def test_binary(self):
        self.p.write_bytes(b'\x00\x00')
        self.assertFalse(sv.Editor([self.p]).path)
    def test_limit(self):
        with self.assertRaises(ValueError): self.e.save('main.py','é'*30001)
    def test_names(self):
        for name in ('.','..','../side','/abs','\tname','a/b','.hidden',''):
            with self.subTest(name=name),self.assertRaises(ValueError): self.e.save(name,'x')
    def test_replaced_with_link(self):
        other=P/'other'
        other.write_text('important')
        self.p.unlink()
        self.p.symlink_to(other)
        try:
            with self.assertRaises(ValueError): self.e.save('main.py','oops')
            self.assertEqual(other.read_text(),'important')
        finally: self.p.unlink()
    def test_draft_recovery(self):
        with patch('services.spawn'): self.e.respond(214,0,'not saved')
        self.assertEqual(next(P.glob('Recovered-*.txt')).read_text(),'not saved')
    def test_run_requires_current_version(self):
        with patch('services.spawn') as run:
            self.e.respond(215,0,'')
            self.assertEqual(run.call_args.args[:4],('cove-terminal','-e','cove-run','main.py'))
            self.p.write_text('changed')
            self.e.respond(215,0,'')
            self.assertEqual(run.call_count,1)

class Preview(unittest.TestCase):
    def setUp(self):
        self.p=P/'pictures'
        self.p.mkdir(exist_ok=True)
        for i in range(2): Image.new('RGB',(20+i,15),'teal').save(self.p/f'{i}.png')
        self.v=sv.Preview([self.p/'0.png'])
    def test_pixels(self): self.assertEqual(len(self.v.pixels),20*15*4)
    def test_cycle(self):
        self.v.respond(191,0,'')
        self.assertEqual(self.v.width,21)
        self.v.respond(192,0,'')
        self.assertEqual(self.v.width,20)
    def test_zoom(self):
        for _ in range(30): self.v.respond(194,0,'')
        self.assertEqual(self.v.zoom,200)
        for _ in range(30): self.v.respond(193,0,'')
        self.assertEqual(self.v.zoom,10)
        self.v.respond(195,0,'')
        self.assertEqual(self.v.zoom,0)
    def test_pdf(self):
        path=P/'two.pdf'
        Image.new('RGB',(45,45),'red').save(path,save_all=True,append_images=[Image.new('RGB',(45,45),'blue')])
        p=sv.Preview([path])
        self.assertEqual(p.total,2)
        page=p.pixels
        p.respond(192,0,'')
        self.assertNotEqual(p.pixels,page)
        p.respond(192,0,'')
        self.assertEqual(p.pdf,2)
    def test_text(self):
        path=P/'hello.csv'
        path.write_text('key,value\nsolar,120')
        self.assertIn(b'solar,120',sv.Preview([path]).respond(0,0,''))
    def test_invalid(self):
        self.assertFalse(sv.Preview([P/'missing']).pixels)
    def test_bad_image(self):
        path=P/'invalid.jpg'
        path.write_bytes(b'bad')
        self.assertFalse(sv.Preview([path]).pixels)

class History(unittest.TestCase):
    def setUp(self):
        self.h=alerts.History()
        self.h.clear()
        if self.h.quiet(): self.h.toggle()
    def tearDown(self): self.h.conn.close()
    def test_markup(self): self.assertEqual(alerts.clean('<b>Cove &amp; friends</b>'),'Cove & friends')
    def test_quiet(self):
        self.h.toggle()
        self.h.add('user','Test','')
        self.assertEqual(self.h.items()[0][-1],0)
        self.assertTrue(self.h.quiet())
    def test_bound(self):
        for i in range(45): self.h.add('a',str(i),'')
        self.assertEqual(len(self.h.items()),40)
    def test_replace(self):
        n=self.h.add('test','Title','1')
        self.assertEqual(n,self.h.add('test','Title','2',n))
        self.assertEqual(len(self.h.items()),1)
        self.assertEqual(self.h.items()[0][3],'2')
    def test_dismiss(self):
        n=self.h.add('test','A','')
        self.h.add('test','B','')
        self.h.clear(n)
        self.assertEqual(len(self.h.items()),1)
        self.h.clear()
        self.assertFalse(self.h.items())
    def test_no_data_execution(self):
        self.h.add('app','a"; DELETE FROM alerts;','body')
        self.assertEqual(len(self.h.items()),1)

class Pins(unittest.TestCase):
    apps={**{str(i):('App','','','') for i in range(18)},**panels.CORE}
    def tearDown(self): panels.PINS.unlink(missing_ok=True)
    def test_fixed(self):
        prior=panels.pins(self.apps)
        panels.toggle(self.apps,'cove-files')
        self.assertEqual(prior,panels.pins(self.apps))
    def test_added_and_removed(self):
        panels.toggle(self.apps,'2')
        self.assertIn('2',panels.pins(self.apps))
        panels.toggle(self.apps,'2')
        self.assertNotIn('2',panels.pins(self.apps))
    def test_invalid_json(self):
        core.atomic(panels.PINS,'bad')
        self.assertIn('cove-terminal',panels.pins(self.apps))
    def test_filtered(self):
        core.atomic(panels.PINS,json.dumps(['2','2','unknown',3,None,'trash',{}]))
        self.assertEqual(['2'],panels.pins(self.apps))
    def test_limit(self):
        for i in range(17): panels.toggle(self.apps,str(i))
        self.assertEqual(len(panels.pins(self.apps)),12)
    def test_running_class(self):
        self.assertTrue(panels.matches('cove-editor','Cove-editor'))
        self.assertTrue(panels.matches('firefox-esr','Firefox'))
        self.assertFalse(panels.matches('cove-files','Cove-preview'))

class Terminal(unittest.TestCase):
    def setUp(self):
        self.t=sv.Terminal(['-e','/bin/bash','--norc','-i'])
        self.addCleanup(self.t.shutdown)
    def wait_for(self,target):
        for _ in range(120):
            self.t.respond(90,0,'')
            if target in self.t.source: return
            time.sleep(.02)
        self.fail(self.t.source)
    def test_pty(self):
        self.t.respond(180,0,'echo $((23*24))\r')
        self.wait_for(b'552')
    def test_resize(self):
        self.t.respond(181,71,'14')
        self.t.respond(180,0,'stty size\r')
        self.wait_for(b'14 71')
    def test_preserve_prompt_on_shrink(self):
        self.t.respond(180,0,'echo $((329*11))\r')
        self.wait_for(b'3619')
        self.t.respond(181,80,'10')
        self.assertIn(b'3619',self.t.source)
        self.assertLess(self.t.screen.cursor.y,10)
    def test_directory(self):
        self.t.respond(180,0,'pwd\r')
        self.wait_for(str(P).encode())
    def test_interrupt(self):
        self.t.respond(180,0,'sleep 10\r')
        time.sleep(.15)
        self.t.respond(183,ord('c'),'')
        self.t.respond(180,0,'echo $((45*2))\r')
        self.wait_for(b'90')
if __name__=='__main__': unittest.main()
